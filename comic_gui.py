#!/usr/bin/env python3
"""
ReadComicOnline Downloader GUI
A modern Windows GUI for the comic downloader with configuration options.
"""

import re
import time
import zipfile
import threading
import queue
import sys
import json
import os
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

# --- Configuration Management ---

CONFIG_FILE = "config.json"
DEFAULT_CONFIG = {
    "image_selector": "#divImage img",
    "title_selector": ".barTitle a",
    "page_load_wait": 10,
    "lazy_load_wait": 10,
    "read_type_param": "readType=1",
    "quality_param": "quality=hq",
    "headless": True,
    "window_width": 1920,
    "window_height": 1080
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
                # Merge with default to ensure all keys exist
                return {**DEFAULT_CONFIG, **config}
        except Exception as e:
            print(f"Error loading config: {e}")
            return DEFAULT_CONFIG
    return DEFAULT_CONFIG

def save_config(config):
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=4)
    except Exception as e:
        print(f"Error saving config: {e}")

# --- UI Components ---

class ConsoleRedirector:
    """Redirect stdout to text widget."""
    def __init__(self, text_widget):
        self.text_widget = text_widget
        self.queue = queue.Queue()
        self.update_thread = threading.Thread(target=self.update_widget, daemon=True)
        self.update_thread.start()

    def write(self, string):
        self.queue.put(string)

    def flush(self):
        pass

    def update_widget(self):
        while True:
            try:
                text = self.queue.get()
                if text:
                    self.text_widget.configure(state='normal')
                    self.text_widget.insert(tk.END, text)
                    self.text_widget.see(tk.END)
                    self.text_widget.configure(state='disabled')
            except:
                pass

class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, app_instance, config):
        super().__init__(parent)
        self.title("Configuration")
        self.geometry("400x550")
        self.config = config.copy()
        self.app = app_instance
        
        # Create UI
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="Website Selectors", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W, pady=(0, 5))
        
        self.entries = {}
        
        self._add_entry(main_frame, "Image CSS Selector:", "image_selector")
        self._add_entry(main_frame, "Title CSS Selector:", "title_selector")
        
        ttk.Label(main_frame, text="Parameters", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W, pady=(15, 5))
        
        self._add_entry(main_frame, "Read Type Param:", "read_type_param")
        self._add_entry(main_frame, "Quality Param:", "quality_param")
        
        ttk.Label(main_frame, text="Timeouts (Seconds)", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W, pady=(15, 5))
        
        self._add_entry(main_frame, "Page Load Wait:", "page_load_wait")
        self._add_entry(main_frame, "Lazy Load Wait:", "lazy_load_wait")

        ttk.Label(main_frame, text="Browser", font=("Segoe UI", 10, "bold")).pack(anchor=tk.W, pady=(15, 5))
        
        self.headless_var = tk.BooleanVar(value=self.config.get("headless", True))
        ttk.Checkbutton(main_frame, text="Headless Mode (Hidden Browser)", variable=self.headless_var).pack(anchor=tk.W)
        
        # Buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(20, 0))
        
        ttk.Button(btn_frame, text="Save", command=self.save).pack(side=tk.RIGHT)
        ttk.Button(btn_frame, text="Cancel", command=self.destroy).pack(side=tk.RIGHT, padx=(0, 10))
        ttk.Button(btn_frame, text="Reset Defaults", command=self.reset).pack(side=tk.LEFT)

    def _add_entry(self, parent, label, key):
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=2)
        ttk.Label(frame, text=label).pack(anchor=tk.W)
        var = tk.StringVar(value=str(self.config.get(key, "")))
        entry = ttk.Entry(frame, textvariable=var)
        entry.pack(fill=tk.X)
        self.entries[key] = var

    def reset(self):
        if messagebox.askyesno("Reset", "Reset all settings to default?"):
            for key, val in DEFAULT_CONFIG.items():
                if key in self.entries:
                    self.entries[key].set(str(val))
            self.headless_var.set(DEFAULT_CONFIG["headless"])

    def save(self):
        try:
            for key, var in self.entries.items():
                val = var.get()
                # Convert numbers
                if key in ["page_load_wait", "lazy_load_wait", "window_width", "window_height"]:
                    val = int(val)
                self.config[key] = val
            
            self.config["headless"] = self.headless_var.get()
            
            save_config(self.config)
            self.app.reload_config()
            self.destroy()
            messagebox.showinfo("Settings", "Configuration saved!")
        except Exception as e:
            messagebox.showerror("Error", f"Invalid values: {e}")

class ComicDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ReadComicOnline Downloader")
        self.root.geometry("700x550")
        self.root.configure(bg="#f0f0f0")
        
        self.config = load_config()
        
        # Configure styles
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TButton", padding=6, relief="flat", background="#0078d7", foreground="white")
        style.map("TButton", background=[('active', '#005a9e')])
        style.configure("Action.TButton", font=("Segoe UI", 9, "bold"))
        style.configure("TLabel", background="#f0f0f0", font=("Segoe UI", 10))
        style.configure("TFrame", background="#f0f0f0")
        style.configure("TLabelframe", background="#f0f0f0", font=("Segoe UI", 9))
        style.configure("TLabelframe.Label", background="#f0f0f0")
        
        # Main Frame
        main_frame = ttk.Frame(root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 20))
        ttk.Label(header_frame, text="Comic Downloader", font=("Segoe UI", 18, "bold")).pack(side=tk.LEFT)
        ttk.Button(header_frame, text="⚙ Settings", command=self.open_settings).pack(side=tk.RIGHT)
        
        # URL Input
        url_frame = ttk.LabelFrame(main_frame, text="Input", padding="10")
        url_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(url_frame, text="Comic URL:").pack(anchor=tk.W)
        self.url_var = tk.StringVar()
        self.url_entry = ttk.Entry(url_frame, textvariable=self.url_var, font=("Segoe UI", 10))
        self.url_entry.pack(fill=tk.X, pady=(5, 10))
        self.url_entry.bind('<Return>', lambda e: self.start_download())
        
        btn_bar = ttk.Frame(url_frame)
        btn_bar.pack(fill=tk.X)
        
        self.download_btn = ttk.Button(btn_bar, text="Download Comic", style="Action.TButton", command=self.start_download)
        self.download_btn.pack(side=tk.RIGHT)
        
        ttk.Button(btn_bar, text="📂 Open Downloads", command=self.open_downloads).pack(side=tk.LEFT)
        
        # Progress
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))
        
        # Log Area
        log_frame = ttk.LabelFrame(main_frame, text="Log", padding="5")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, state='disabled', font=("Consolas", 9), bg="white")
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Redirect stdout
        sys.stdout = ConsoleRedirector(self.log_text)
        sys.stderr = ConsoleRedirector(self.log_text)
        
        self.is_downloading = False

    def reload_config(self):
        self.config = load_config()
        print("Configuration reloaded.")

    def open_settings(self):
        SettingsDialog(self.root, self, self.config)

    def open_downloads(self):
        import os
        path = Path("downloads").absolute()
        path.mkdir(exist_ok=True)
        os.startfile(path)

    def start_download(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Input Error", "Please enter a valid URL")
            return
        
        if self.is_downloading:
            return
            
        self.is_downloading = True
        self.download_btn.configure(state='disabled')
        self.progress_var.set(0)
        self.log_text.configure(state='normal')
        self.log_text.delete(1.0, tk.END)
        self.log_text.configure(state='disabled')
        
        # Pass current config to the thread
        threading.Thread(target=self.download_process, args=(url, self.config), daemon=True).start()

    def download_process(self, url, config):
        try:
            download_comic_logic(url, config, self.update_progress)
        except Exception as e:
            print(f"\nError: {e}")
        finally:
            self.is_downloading = False
            self.root.after(0, lambda: self.download_btn.configure(state='normal'))

    def update_progress(self, value):
        self.progress_var.set(value)


# --- Core Logic ---

def sanitize(name):
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    return re.sub(r'\s+', ' ', name).strip()[:100]

def get_driver(headless=True, width=1920, height=1080):
    options = Options()
    if headless:
        options.add_argument('--headless=new')
    options.add_argument('--disable-gpu')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument(f'--window-size={width},{height}')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    options.add_argument('--log-level=3')
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
        'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
    })
    return driver

def download_comic_logic(url, config, progress_callback):
    print(f"Processing: {url}")
    
    # Use config params
    read_type = config.get("read_type_param", "readType=1")
    quality = config.get("quality_param", "quality=hq")
    
    # Force ReadType=1
    if 'readType=' in url:
        # simple regex replace if number matches
        url = re.sub(r'readType=\d+', read_type, url)
    else:
        url += f'&{read_type}' if '?' in url else f'?{read_type}'
        
    if 'quality=' not in url:
        url += f'&{quality}'
        
    print("Starting browser engine...")
    driver = get_driver(
        headless=config.get("headless", True),
        width=config.get("window_width", 1920),
        height=config.get("window_height", 1080)
    )
    
    try:
        driver.get(url)
        wait_time = config.get("page_load_wait", 10)
        print(f"Waiting for page to load ({wait_time}s)...")
        progress_callback(5)
        time.sleep(wait_time)
        
        # Get title
        try:
            title_sel = config.get("title_selector", ".barTitle a")
            title = driver.find_element(By.CSS_SELECTOR, title_sel).text.strip()
        except:
            title = driver.title.split(' - ')[0].strip()
        title = re.sub(r'\s*Read\s+Online.*', '', title, flags=re.IGNORECASE)
        print(f"Title: {title}")
        
        output_dir = Path("downloads") / sanitize(title)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Find images
        print("Scanning for images...")
        img_sel = config.get("image_selector", "#divImage img")
        img_elements = driver.find_elements(By.CSS_SELECTOR, img_sel)
        total = len(img_elements)
        print(f"Found {total} pages.")
        
        if total == 0:
            print("Error: No images found! Check selectors in Settings.")
            return

        lazy_wait = config.get("lazy_load_wait", 10)

        for i, img in enumerate(img_elements, 1):
            filepath = output_dir / f"page_{i:03d}.png"
            
            # Update progress
            pct = 5 + (i / total * 90)
            progress_callback(pct)
            
            if filepath.exists() and filepath.stat().st_size > 10000:
                print(f"[{i}/{total}] Skipped (Exists)")
                continue

            print(f"[{i}/{total}] Capturing...", end=' ', flush=True)
            
            try:
                # Scroll to image
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", img)
                time.sleep(0.5)
                
                # Wait for load
                loaded = False
                for _ in range(lazy_wait * 2): # check every 0.5s
                    is_complete = driver.execute_script("return arguments[0].complete && arguments[0].naturalHeight > 100", img)
                    if is_complete:
                        loaded = True
                        break
                    time.sleep(0.5)
                
                if not loaded:
                    print("FAILED (Timeout)")
                    continue

                # Resize window
                w = driver.execute_script("return arguments[0].naturalWidth", img)
                h = driver.execute_script("return arguments[0].naturalHeight", img)
                
                if h > 0:
                    driver.set_window_size(max(1920, w + 100), h + 200)
                    driver.execute_script("arguments[0].scrollIntoView({block: 'start', inline: 'start'});", img)
                    time.sleep(0.5)
                    
                    img.screenshot(str(filepath))
                    
                    if filepath.exists() and filepath.stat().st_size > 10000:
                        print(f"OK ({w}x{h})")
                    else:
                        print("FAILED (Small)")
                else:
                    print("FAILED (0 height)")
                    
            except Exception as e:
                print(f"Error: {e}")

    finally:
        driver.quit()
        
    # CBZ
    print("Creating CBZ archive...")
    cbz_path = output_dir.with_suffix('.cbz')
    image_files = sorted(list(output_dir.glob('page_*')))
    if image_files:
        with zipfile.ZipFile(cbz_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for img in image_files:
                zf.write(img, img.name)
    
    progress_callback(100)
    print(f"DONE! Saved to: {cbz_path}")
    messagebox.showinfo("Success", f"Downloaded: {title}")


if __name__ == "__main__":
    root = tk.Tk()
    app = ComicDownloaderApp(root)
    root.mainloop()
