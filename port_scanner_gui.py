import socket
import threading
from queue import Queue
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText

class PortScannerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Port Scanner")
        self.root.geometry("600x500")
        self.root.resizable(False, False)
        
        self.create_widgets()
        self.scan_queue = Queue()
        self.running = False
        
    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Target input
        target_frame = ttk.Frame(main_frame)
        target_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(target_frame, text="Target URL/IP:").pack(side=tk.LEFT)
        self.target_entry = ttk.Entry(target_frame, width=40)
        self.target_entry.pack(side=tk.LEFT, padx=5)
        self.target_entry.insert(0, "example.com")
        
        # Port range input
        port_frame = ttk.Frame(main_frame)
        port_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(port_frame, text="Port Range:").pack(side=tk.LEFT)
        self.start_port = ttk.Entry(port_frame, width=8)
        self.start_port.pack(side=tk.LEFT, padx=5)
        self.start_port.insert(0, "1")
        
        ttk.Label(port_frame, text="to").pack(side=tk.LEFT)
        self.end_port = ttk.Entry(port_frame, width=8)
        self.end_port.pack(side=tk.LEFT, padx=5)
        self.end_port.insert(0, "1024")
        
        # Threads input
        threads_frame = ttk.Frame(main_frame)
        threads_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(threads_frame, text="Threads:").pack(side=tk.LEFT)
        self.threads_entry = ttk.Entry(threads_frame, width=8)
        self.threads_entry.pack(side=tk.LEFT, padx=5)
        self.threads_entry.insert(0, "50")
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        self.scan_button = ttk.Button(button_frame, text="Start Scan", command=self.start_scan)
        self.scan_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="Stop Scan", command=self.stop_scan, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        self.clear_button = ttk.Button(button_frame, text="Clear Results", command=self.clear_results)
        self.clear_button.pack(side=tk.LEFT, padx=5)
        
        # Results area
        results_frame = ttk.Frame(main_frame)
        results_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(results_frame, text="Scan Results:").pack(anchor=tk.W)
        
        self.results_text = ScrolledText(results_frame, wrap=tk.WORD, width=70, height=20)
        self.results_text.pack(fill=tk.BOTH, expand=True)
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN).pack(fill=tk.X, pady=5)
        
    def resolve_hostname(self, target):
        try:
            ip = socket.gethostbyname(target)
            return ip
        except socket.gaierror:
            messagebox.showerror("Error", f"Could not resolve hostname: {target}")
            return None
        
    def scan_port(self, target_ip, port):
        if not self.running:
            return
            
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex((target_ip, port))
            if result == 0:
                try:
                    service = socket.getservbyport(port)
                except:
                    service = "unknown"
                    
                self.results_text.insert(tk.END, f"Port {port} is open ({service})\n")
                self.results_text.see(tk.END)
                self.root.update()
            sock.close()
        except:
            pass
            
        self.scan_queue.task_done()
        
    def worker(self, target_ip):
        while self.running:
            port = self.scan_queue.get()
            self.scan_port(target_ip, port)
            
    def start_scan(self):
        target = self.target_entry.get().strip()
        if not target:
            messagebox.showerror("Error", "Please enter a target URL or IP address")
            return
            
        try:
            start_port = int(self.start_port.get())
            end_port = int(self.end_port.get())
            if start_port < 1 or start_port > 65535 or end_port < 1 or end_port > 65535:
                raise ValueError
            if start_port > end_port:
                messagebox.showerror("Error", "Start port must be less than or equal to end port")
                return
        except ValueError:
            messagebox.showerror("Error", "Please enter valid port numbers (1-65535)")
            return
            
        try:
            num_threads = int(self.threads_entry.get())
            if num_threads < 1 or num_threads > 200:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number of threads (1-200)")
            return
            
        # Resolve hostname to IP
        target_ip = self.resolve_hostname(target)
        if not target_ip:
            return
            
        self.running = True
        self.scan_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        
        self.results_text.insert(tk.END, f"Starting scan on {target} ({target_ip}) ports {start_port}-{end_port}\n")
        self.results_text.see(tk.END)
        self.root.update()
        
        # Populate queue with ports to scan
        for port in range(start_port, end_port + 1):
            self.scan_queue.put(port)
            
        # Create and start worker threads
        self.threads = []
        for _ in range(num_threads):
            t = threading.Thread(target=self.worker, args=(target_ip,), daemon=True)
            t.start()
            self.threads.append(t)
            
        # Start a thread to monitor the queue
        self.monitor_thread = threading.Thread(target=self.monitor_queue, daemon=True)
        self.monitor_thread.start()
        
    def monitor_queue(self):
        while self.running and not self.scan_queue.empty():
            self.status_var.set(f"Scanning... Ports remaining: {self.scan_queue.qsize()}")
            self.root.update()
            self.root.after(100)
            
        if self.running:
            self.status_var.set("Scan completed")
            self.scan_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            self.running = False
            
    def stop_scan(self):
        self.running = False
        self.status_var.set("Scan stopped by user")
        self.scan_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        
    def clear_results(self):
        self.results_text.delete(1.0, tk.END)

if __name__ == "__main__":
    root = tk.Tk()
    app = PortScannerApp(root)
    root.mainloop()
