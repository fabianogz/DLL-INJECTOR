#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import threading

from dll_injector import DLLInjector
from process_manager import ProcessManager
from styles import ModernStyles

class DLLInjectorGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("DLL INJECTOR")
        self.root.geometry("450x580")
        self.root.resizable(False, False)
        
        
        icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
        if os.path.exists(icon_path):
            try:
                self.root.iconphoto(True, tk.PhotoImage(file=icon_path))
            except:
                pass
        
        self.styles = ModernStyles()
        self.styles.apply_theme(self.root)
        
        self.dll_injector = DLLInjector()
        self.process_manager = ProcessManager()
        
        self.selected_process = None
        self.selected_dll = None
        
        self.setup_ui()
        self.refresh_processes()
        
    def setup_ui(self):
        main_frame = ttk.Frame(self.root, style="Card.TFrame")
        main_frame.pack(fill="both", expand=True, padx=15, pady=15)
        
        title_label = ttk.Label(main_frame, text="DLL INJECTOR", style="Title.TLabel")
        title_label.pack(pady=(0, 25))
        
        self.setup_process_section(main_frame)
        self.setup_dll_section(main_frame)
        self.setup_inject_section(main_frame)
        self.setup_status_section(main_frame)
        
    def setup_process_section(self, parent):
        process_frame = ttk.LabelFrame(parent, text="Process", style="Section.TLabelframe")
        process_frame.pack(fill="x", pady=(0, 20))
        
        search_frame = ttk.Frame(process_frame)
        search_frame.pack(fill="x", padx=15, pady=(10, 5))
        
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self.filter_processes)
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, 
                               style="Modern.TEntry", font=("Segoe UI", 10))
        search_entry.pack(side="left", fill="x", expand=True)
        search_entry.insert(0, "Search processes...")
        search_entry.bind("<FocusIn>", self.on_search_focus_in)
        search_entry.bind("<FocusOut>", self.on_search_focus_out)
        
        refresh_btn = ttk.Button(search_frame, text="⟳", style="Icon.TButton",
                               command=self.refresh_processes, width=3)
        refresh_btn.pack(side="right", padx=(10, 0))
        
        list_frame = ttk.Frame(process_frame)
        list_frame.pack(fill="both", expand=True, padx=15, pady=(5, 15))
        
        columns = ("PID", "Name", "Arch")
        self.process_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=8)
        
        self.process_tree.heading("PID", text="PID")
        self.process_tree.heading("Name", text="Process Name")
        self.process_tree.heading("Arch", text="Arch")
        
        self.process_tree.column("PID", width=60, anchor="center")
        self.process_tree.column("Name", width=250)
        self.process_tree.column("Arch", width=50, anchor="center")
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.process_tree.yview)
        self.process_tree.configure(yscrollcommand=scrollbar.set)
        
        self.process_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.process_tree.bind("<<TreeviewSelect>>", self.on_process_select)
        
    def setup_dll_section(self, parent):
        dll_frame = ttk.LabelFrame(parent, text="DLL File", style="Section.TLabelframe")
        dll_frame.pack(fill="x", pady=(0, 20))
        
        dll_inner = ttk.Frame(dll_frame)
        dll_inner.pack(fill="x", padx=15, pady=15)
        
        self.dll_label = ttk.Label(dll_inner, text="No DLL selected", style="Body.TLabel")
        self.dll_label.pack(anchor="w", pady=(0, 10))
        
        select_dll_btn = ttk.Button(dll_inner, text="Select DLL File", style="Secondary.TButton",
                                  command=self.select_dll)
        select_dll_btn.pack(fill="x")
        
    def setup_inject_section(self, parent):
        controls_frame = ttk.Frame(parent)
        controls_frame.pack(fill="x", pady=(0, 20))
        
        self.inject_btn = ttk.Button(controls_frame, text="INJECT", style="Primary.TButton",
                                   command=self.inject_dll, state="disabled")
        self.inject_btn.pack(fill="x", pady=(0, 10))
        
        aux_frame = ttk.Frame(controls_frame)
        aux_frame.pack(fill="x")
        
        self.eject_btn = ttk.Button(aux_frame, text="Eject", style="Secondary.TButton",
                                  command=self.eject_dll, state="disabled")
        self.eject_btn.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        check_btn = ttk.Button(aux_frame, text="Verify", style="Secondary.TButton",
                             command=self.check_injection)
        check_btn.pack(side="right", fill="x", expand=True, padx=(5, 0))
        
    def setup_status_section(self, parent):
        status_frame = ttk.LabelFrame(parent, text="Status", style="Section.TLabelframe")
        status_frame.pack(fill="x")
        
        status_inner = ttk.Frame(status_frame)
        status_inner.pack(fill="x", padx=15, pady=15)
        
        self.status_label = ttk.Label(status_inner, text="Ready", style="Status.TLabel")
        self.status_label.pack(anchor="w")
        
    def on_search_focus_in(self, event):
        if event.widget.get() == "Search processes...":
            event.widget.delete(0, tk.END)
            event.widget.config(foreground=self.styles.colors['text_primary'])
            
    def on_search_focus_out(self, event):
        if not event.widget.get():
            event.widget.insert(0, "Search processes...")
            event.widget.config(foreground=self.styles.colors['text_muted'])
        
    def refresh_processes(self):
        try:
            if hasattr(self, 'process_tree'):
                for item in self.process_tree.get_children():
                    self.process_tree.delete(item)
                    
                processes = self.process_manager.get_processes()
                
                for proc in processes:
                    self.process_tree.insert("", "end", values=(
                        proc['pid'],
                        proc['name'],
                        proc['arch']
                    ))
                    
                self.update_status(f"Loaded {len(processes)} processes")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load processes: {e}")
            
    def filter_processes(self, *args):
        search_term = self.search_var.get().lower()
        if search_term == "search processes...":
            search_term = ""
        
        if hasattr(self, 'process_tree'):
            for item in self.process_tree.get_children():
                self.process_tree.delete(item)
                
            processes = self.process_manager.get_processes()
            filtered = [p for p in processes if search_term in p['name'].lower()]
            
            for proc in filtered:
                self.process_tree.insert("", "end", values=(
                    proc['pid'],
                    proc['name'],
                    proc['arch']
                ))
            
    def on_process_select(self, event):
        selection = self.process_tree.selection()
        if selection:
            item = self.process_tree.item(selection[0])
            values = item['values']
            
            self.selected_process = {
                'pid': int(values[0]),
                'name': values[1],
                'arch': values[2]
            }
            
            self.update_inject_button()
            self.update_status(f"Selected: {self.selected_process['name']} (PID: {self.selected_process['pid']})")
            
    def select_dll(self):
        file_path = filedialog.askopenfilename(
            title="Select DLL for injection",
            filetypes=[("Dynamic Link Library", "*.dll"), ("All files", "*.*")]
        )
        
        if file_path:
            self.selected_dll = file_path
            filename = os.path.basename(file_path)
            self.dll_label.config(text=f"Selected: {filename}", 
                                foreground=self.styles.colors['accent_primary'])
            self.update_inject_button()
            self.update_status(f"DLL selected: {filename}")
            
    def update_inject_button(self):
        if self.selected_process and self.selected_dll:
            self.inject_btn.config(state="normal")
        else:
            self.inject_btn.config(state="disabled")
            
    def inject_dll(self):
        if not self.selected_process or not self.selected_dll:
            messagebox.showwarning("Warning", "Please select a process and DLL first!")
            return
            
        def inject_thread():
            try:
                self.inject_btn.config(state="disabled", text="INJECTING...")
                self.update_status("Starting injection...")
                
                success = self.dll_injector.inject(
                    self.selected_process['pid'],
                    self.selected_dll,
                    stealth_mode=True
                )
                
                if success:
                    self.update_status("✓ DLL injected successfully!")
                    self.eject_btn.config(state="normal")
                    messagebox.showinfo("Success", "DLL injected successfully!")
                else:
                    self.update_status("✗ DLL injection failed")
                    messagebox.showerror("Error", "DLL injection failed!")
                    
            except Exception as e:
                self.update_status(f"✗ Error: {e}")
                messagebox.showerror("Error", f"Injection error: {e}")
            finally:
                self.inject_btn.config(state="normal", text="INJECT")
                
        threading.Thread(target=inject_thread, daemon=True).start()
        
    def eject_dll(self):
        try:
            success = self.dll_injector.eject(self.selected_process['pid'])
            if success:
                self.update_status("✓ DLL ejected successfully!")
                self.eject_btn.config(state="disabled")
                messagebox.showinfo("Success", "DLL ejected successfully!")
            else:
                self.update_status("✗ DLL ejection failed")
                messagebox.showerror("Error", "DLL ejection failed!")
        except Exception as e:
            messagebox.showerror("Error", f"Ejection error: {e}")
            
    def check_injection(self):
        if not self.selected_process:
            messagebox.showwarning("Warning", "Please select a process first!")
            return
            
        try:
            is_injected = self.dll_injector.is_injected(
                self.selected_process['pid'], 
                self.selected_dll
            )
            
            if is_injected:
                messagebox.showinfo("Status", "✓ DLL is injected in the process!")
            else:
                messagebox.showinfo("Status", "✗ DLL not found in the process")
                
        except Exception as e:
            messagebox.showerror("Error", f"Verification error: {e}")
            
    def update_status(self, message):
        self.status_label.config(text=message)
        self.root.update_idletasks()
        
    def run(self):
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.root.destroy()

def main():
    try:
        app = DLLInjectorGUI()
        app.run()
    except Exception as e:
        messagebox.showerror("Fatal Error", f"Application error: {e}")

if __name__ == "__main__":
    main()