#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import ctypes
import ctypes.wintypes
import psutil
import os
import sys
from ctypes import wintypes, byref, sizeof, Structure, c_char

TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE_VALUE = -1

class PROCESSENTRY32(Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(wintypes.ULONG)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", c_char * 260)
    ]

class ProcessManager:
    def __init__(self):
        self.kernel32 = ctypes.windll.kernel32
        self.psapi = ctypes.windll.psapi
        
        self.kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        self.kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        
        self.kernel32.Process32First.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
        self.kernel32.Process32First.restype = wintypes.BOOL
        
        self.kernel32.Process32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
        self.kernel32.Process32Next.restype = wintypes.BOOL
        
        self.kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel32.OpenProcess.restype = wintypes.HANDLE
        
        self.kernel32.IsWow64Process.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)]
        self.kernel32.IsWow64Process.restype = wintypes.BOOL
        
    def get_processes(self):
        processes = []
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'exe', 'username']):
                try:
                    proc_info = proc.info
                    if proc_info['pid'] == 0:
                        continue
                        
                    arch = self._get_process_architecture(proc_info['pid'])
                    
                    exe_path = proc_info.get('exe', 'N/A')
                    if exe_path:
                        exe_path = os.path.basename(exe_path)
                    else:
                        exe_path = proc_info['name']
                        
                    username = proc_info.get('username', 'N/A')
                    if username:
                        username = username.split('\\')[-1]
                        
                    process_data = {
                        'pid': proc_info['pid'],
                        'name': proc_info['name'],
                        'exe': exe_path,
                        'arch': arch,
                        'username': username,
                        'injected': False
                    }
                    
                    processes.append(process_data)
                    
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
                    
        except Exception as e:
            print(f"Error listing processes: {e}")
            processes = self._get_processes_winapi()
            
        processes.sort(key=lambda x: x['name'].lower())
        
        return processes
        
    def _get_processes_winapi(self):
        processes = []
        
        try:
            h_snapshot = self.kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
            if h_snapshot == INVALID_HANDLE_VALUE:
                return processes
                
            try:
                pe32 = PROCESSENTRY32()
                pe32.dwSize = sizeof(PROCESSENTRY32)
                
                if self.kernel32.Process32First(h_snapshot, byref(pe32)):
                    while True:
                        try:
                            pid = pe32.th32ProcessID
                            name = pe32.szExeFile.decode('utf-8', errors='ignore')
                            
                            if pid > 0 and name:
                                arch = self._get_process_architecture(pid)
                                
                                process_data = {
                                    'pid': pid,
                                    'name': name,
                                    'exe': name,
                                    'arch': arch,
                                    'username': 'N/A',
                                    'injected': False
                                }
                                
                                processes.append(process_data)
                                
                        except Exception:
                            pass
                            
                        if not self.kernel32.Process32Next(h_snapshot, byref(pe32)):
                            break
                            
            finally:
                self.kernel32.CloseHandle(h_snapshot)
                
        except Exception as e:
            print(f"Windows API error: {e}")
            
        return processes
        
    def _get_process_architecture(self, pid):
        try:
            h_process = self.kernel32.OpenProcess(0x1000, False, pid)
            if not h_process:
                h_process = self.kernel32.OpenProcess(0x0400, False, pid)
                
            if h_process:
                try:
                    is_wow64 = wintypes.BOOL()
                    if self.kernel32.IsWow64Process(h_process, byref(is_wow64)):
                        if is_wow64.value:
                            return "x86"
                        else:
                            if sys.maxsize > 2**32:
                                return "x64"
                            else:
                                return "x86"
                    else:
                        return "x64" if sys.maxsize > 2**32 else "x86"
                        
                finally:
                    self.kernel32.CloseHandle(h_process)
            else:
                return "x64" if sys.maxsize > 2**32 else "x86"
                
        except Exception:
            return "x64" if sys.maxsize > 2**32 else "x86"
            
    def get_process_info(self, pid):
        try:
            proc = psutil.Process(pid)
            
            info = {
                'pid': proc.pid,
                'name': proc.name(),
                'exe': proc.exe() if proc.exe() else 'N/A',
                'cmdline': ' '.join(proc.cmdline()) if proc.cmdline() else 'N/A',
                'status': proc.status(),
                'username': proc.username() if proc.username() else 'N/A',
                'create_time': proc.create_time(),
                'arch': self._get_process_architecture(pid)
            }
            
            try:
                memory_info = proc.memory_info()
                info['memory'] = {
                    'rss': memory_info.rss,
                    'vms': memory_info.vms
                }
            except:
                info['memory'] = {'rss': 0, 'vms': 0}
                
            try:
                info['cpu_percent'] = proc.cpu_percent()
            except:
                info['cpu_percent'] = 0.0
                
            return info
            
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None
            
    def is_process_running(self, pid):
        try:
            return psutil.pid_exists(pid)
        except:
            return False
            
    def get_process_modules(self, pid):
        modules = []
        
        try:
            proc = psutil.Process(pid)
            for dll in proc.memory_maps():
                if dll.path and dll.path.lower().endswith('.dll'):
                    modules.append({
                        'name': os.path.basename(dll.path),
                        'path': dll.path,
                        'size': getattr(dll, 'rss', 0)
                    })
                    
        except Exception:
            pass
            
        return modules
        
    def filter_processes(self, processes, search_term):
        if not search_term:
            return processes
            
        search_term = search_term.lower()
        filtered = []
        
        for proc in processes:
            if (search_term in proc['name'].lower() or 
                search_term in str(proc['pid']) or
                search_term in proc.get('username', '').lower()):
                filtered.append(proc)
                
        return filtered