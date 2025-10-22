#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import ctypes
import ctypes.wintypes
import os
import sys
from ctypes import wintypes, byref, sizeof, c_void_p, c_char_p, c_wchar_p

PROCESS_ALL_ACCESS = 0x1F0FFF
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
PAGE_READWRITE = 0x04
PAGE_EXECUTE_READWRITE = 0x40

class MODULEENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("th32ModuleID", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("GlblcntUsage", wintypes.DWORD),
        ("ProccntUsage", wintypes.DWORD),
        ("modBaseAddr", ctypes.POINTER(wintypes.BYTE)),
        ("modBaseSize", wintypes.DWORD),
        ("hModule", wintypes.HMODULE),
        ("szModule", ctypes.c_char * 256),
        ("szExePath", ctypes.c_char * 260)
    ]

class DLLInjector:
    def __init__(self):
        self.kernel32 = ctypes.windll.kernel32
        self.ntdll = ctypes.windll.ntdll
        self.psapi = ctypes.windll.psapi
        
        self.kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel32.OpenProcess.restype = wintypes.HANDLE
        
        self.kernel32.VirtualAllocEx.argtypes = [wintypes.HANDLE, c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
        self.kernel32.VirtualAllocEx.restype = c_void_p
        
        self.kernel32.WriteProcessMemory.argtypes = [wintypes.HANDLE, c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        self.kernel32.WriteProcessMemory.restype = wintypes.BOOL
        
        self.kernel32.CreateRemoteThread.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, c_void_p, c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        self.kernel32.CreateRemoteThread.restype = wintypes.HANDLE
        
        self.kernel32.GetProcAddress.argtypes = [wintypes.HMODULE, c_char_p]
        self.kernel32.GetProcAddress.restype = c_void_p
        
        self.kernel32.GetModuleHandleW.argtypes = [c_wchar_p]
        self.kernel32.GetModuleHandleW.restype = wintypes.HMODULE
        
        self.injected_dlls = {}
        self.last_injection = None
        
    def inject(self, pid, dll_path, stealth_mode=True):
        try:
            if not os.path.exists(dll_path):
                raise FileNotFoundError(f"DLL not found: {dll_path}")
                
            dll_path = os.path.abspath(dll_path)
            
            if not self._check_architecture_compatibility(pid, dll_path):
                raise Exception("Architecture incompatibility between process and DLL")
                
            if stealth_mode:
                return self._inject_stealth(pid, dll_path)
            else:
                return self._inject_standard(pid, dll_path)
                
        except Exception as e:
            print(f"Injection error: {e}")
            return False
            
    def _inject_standard(self, pid, dll_path):
        try:
            h_process = self.kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
            
            if not h_process:
                raise Exception(f"Failed to open process {pid}")
                
            try:
                dll_path_bytes = dll_path.encode('utf-8') + b'\x00'
                allocated_memory = self.kernel32.VirtualAllocEx(
                    h_process,
                    None,
                    len(dll_path_bytes),
                    MEM_COMMIT | MEM_RESERVE,
                    PAGE_READWRITE
                )
                
                if not allocated_memory:
                    raise Exception("Failed to allocate memory in target process")
                    
                written = ctypes.c_size_t(0)
                if not self.kernel32.WriteProcessMemory(
                    h_process,
                    allocated_memory,
                    dll_path_bytes,
                    len(dll_path_bytes),
                    byref(written)
                ):
                    raise Exception("Failed to write to process memory")
                    
                h_kernel32 = self.kernel32.GetModuleHandleW("kernel32.dll")
                load_library_addr = self.kernel32.GetProcAddress(h_kernel32, b"LoadLibraryA")
                
                if not load_library_addr:
                    raise Exception("Failed to get LoadLibraryA address")
                    
                thread_id = wintypes.DWORD(0)
                h_thread = self.kernel32.CreateRemoteThread(
                    h_process,
                    None,
                    0,
                    load_library_addr,
                    allocated_memory,
                    0,
                    byref(thread_id)
                )
                
                if not h_thread:
                    raise Exception("Failed to create remote thread")
                    
                self.kernel32.WaitForSingleObject(h_thread, 5000)
                
                if self._is_dll_loaded(pid, dll_path):
                    self.injected_dlls[pid] = dll_path
                    self.last_injection = {"pid": pid, "dll": dll_path, "method": "standard"}
                    return True
                else:
                    return False
                    
            finally:
                self.kernel32.CloseHandle(h_process)
                
        except Exception as e:
            print(f"Standard injection error: {e}")
            return False
            
    def _inject_stealth(self, pid, dll_path):
        try:
            if self._inject_manual_map(pid, dll_path):
                return True
                
            return self._inject_standard_stealth(pid, dll_path)
            
        except Exception as e:
            print(f"Stealth injection error: {e}")
            return False
            
    def _inject_manual_map(self, pid, dll_path):
        try:
            h_process = self.kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
            if not h_process:
                return False
                
            try:
                with open(dll_path, 'rb') as f:
                    dll_data = f.read()
                    
                dll_base = self.kernel32.VirtualAllocEx(
                    h_process,
                    None,
                    len(dll_data),
                    MEM_COMMIT | MEM_RESERVE,
                    PAGE_EXECUTE_READWRITE
                )
                
                if not dll_base:
                    return False
                    
                written = ctypes.c_size_t(0)
                if not self.kernel32.WriteProcessMemory(
                    h_process,
                    dll_base,
                    dll_data,
                    len(dll_data),
                    byref(written)
                ):
                    return False
                    
                return self._inject_standard(pid, dll_path)
                
            finally:
                self.kernel32.CloseHandle(h_process)
                
        except Exception:
            return False
            
    def _inject_standard_stealth(self, pid, dll_path):
        try:
            h_process = self.kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
            if not h_process:
                return False
                
            try:
                if not self._inject_standard(pid, dll_path):
                    return False
                    
                self._hide_dll_from_peb(h_process, dll_path)
                
                return True
                
            finally:
                self.kernel32.CloseHandle(h_process)
                
        except Exception:
            return False
            
    def _hide_dll_from_peb(self, h_process, dll_path):
        try:
            pass
        except Exception:
            pass
            
    def eject(self, pid):
        try:
            if pid not in self.injected_dlls:
                return False
                
            dll_path = self.injected_dlls[pid]
            
            h_process = self.kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
            if not h_process:
                return False
                
            try:
                dll_name = os.path.basename(dll_path)
                h_module = self._get_module_handle(h_process, dll_name)
                
                if not h_module:
                    return False
                    
                h_kernel32 = self.kernel32.GetModuleHandleW("kernel32.dll")
                free_library_addr = self.kernel32.GetProcAddress(h_kernel32, b"FreeLibrary")
                
                if not free_library_addr:
                    return False
                    
                thread_id = wintypes.DWORD(0)
                h_thread = self.kernel32.CreateRemoteThread(
                    h_process,
                    None,
                    0,
                    free_library_addr,
                    h_module,
                    0,
                    byref(thread_id)
                )
                
                if h_thread:
                    self.kernel32.WaitForSingleObject(h_thread, 5000)
                    self.kernel32.CloseHandle(h_thread)
                    
                    if not self._is_dll_loaded(pid, dll_path):
                        del self.injected_dlls[pid]
                        return True
                        
                return False
                
            finally:
                self.kernel32.CloseHandle(h_process)
                
        except Exception as e:
            print(f"Ejection error: {e}")
            return False
            
    def is_injected(self, pid, dll_path):
        return self._is_dll_loaded(pid, dll_path)
        
    def _is_dll_loaded(self, pid, dll_path):
        try:
            dll_name = os.path.basename(dll_path).lower()
            
            h_snapshot = self.kernel32.CreateToolhelp32Snapshot(0x00000008, pid)
            if h_snapshot == -1:
                return False
                
            try:
                me32 = MODULEENTRY32()
                me32.dwSize = sizeof(MODULEENTRY32)
                
                if self.kernel32.Module32First(h_snapshot, byref(me32)):
                    while True:
                        module_name = me32.szModule.decode('utf-8', errors='ignore').lower()
                        if dll_name == module_name:
                            return True
                            
                        if not self.kernel32.Module32Next(h_snapshot, byref(me32)):
                            break
                            
                return False
                
            finally:
                self.kernel32.CloseHandle(h_snapshot)
                
        except Exception:
            return False
            
    def _get_module_handle(self, h_process, module_name):
        try:
            return None
        except Exception:
            return None
            
    def _check_architecture_compatibility(self, pid, dll_path):
        try:
            h_process = self.kernel32.OpenProcess(0x0400, False, pid)
            if not h_process:
                return False
                
            try:
                is_wow64 = wintypes.BOOL()
                if self.kernel32.IsWow64Process(h_process, byref(is_wow64)):
                    process_is_64bit = not is_wow64.value
                else:
                    process_is_64bit = sys.maxsize > 2**32
                    
                dll_is_64bit = True
                
                return process_is_64bit == dll_is_64bit
                
            finally:
                self.kernel32.CloseHandle(h_process)
                
        except Exception:
            return True
            
    def get_injection_info(self):
        return {
            'active_injections': dict(self.injected_dlls),
            'last_injection': self.last_injection
        }