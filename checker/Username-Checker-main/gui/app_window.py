import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import random
import string
import os
import csv
import json
import uuid
import webbrowser
from datetime import datetime
from typing import Dict, List, Optional, Any

from gui.ui_components import ModernUI
from gui.widgets import Toast
from utils.notifications import notification_manager
from utils.animations import AnimationEngine
from utils.validators import InputValidator
from utils.database import db
from core.engine import AuditEngine
from config.settings import settings
from config.theme_manager import get_theme_manager
from core.platforms import ProxyManager
from core.proxy_checker import check_proxies
from utils.logger import get_logger
from config.paths import EXPORTS_DIR, CACHE_DIR, ensure_runtime_layout


class AppWindow:
    
    def __init__(self):
        self.logger = get_logger("AppWindow")
        
        
        self.root = tk.Tk()
        ensure_runtime_layout()
        self.root.title("Username Checker")
        self.root.geometry("1000x700")
        self.root.minsize(950, 650)
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        
        try:
            self.root.tk.call('tk', 'useinputmethods', '-displayof', self.root, False)
        except:
            pass
        
        
        self.root.withdraw()
        self.root.resizable(True, True)
        
        try:
            import ctypes
            from ctypes import wintypes
            self.root.update_idletasks()
            hwnd = self.root.winfo_id()
            hwnd = ctypes.c_void_p(hwnd)
            DWM_BLURBEHIND = ctypes.c_int
            DWMWA_NCRENDERING_POLICY = 2
            DWMNCRP_DISABLED = 1
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_NCRENDERING_POLICY,
                ctypes.byref(ctypes.c_int(DWMNCRP_DISABLED)),
                ctypes.sizeof(ctypes.c_int)
            )
            
            DWMWA_TRANSITIONS_FORCEDISABLED = 3
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_TRANSITIONS_FORCEDISABLED,
                ctypes.byref(ctypes.c_int(1)),
                ctypes.sizeof(ctypes.c_int)
            )
            DWMWA_DISALLOW_PEEK = 12
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_DISALLOW_PEEK,
                ctypes.byref(ctypes.c_int(1)),
                ctypes.sizeof(ctypes.c_int)
            )
            
            GWL_EXSTYLE = -20
            WS_EX_COMPOSITED = 0x02000000
            WS_EX_LAYERED = 0x00080000
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            new_style = style & ~(WS_EX_COMPOSITED | WS_EX_LAYERED)
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
            
            
        except Exception:
            pass
        
        self.root.configure(bg='#1c1c1c')
        
        
        try:
            self.root.tk.call('tk', 'useinputmethods', '-displayof', self.root, False)
        except:
            pass
        
        self.theme_manager = get_theme_manager(self.root)
        
        self.theme_manager.current_theme = None
        
        success = self.theme_manager.apply_theme('sun-valley-dark')
        
        if self.theme_manager.current_theme != 'sun-valley-dark':
            
            self.theme_manager.current_theme = None
            self.theme_manager.apply_theme('sun-valley-dark')
        
        style = ttk.Style()
        style.configure('Card.TFrame', relief='flat', borderwidth=0)
        style.configure('Accent.TButton', font=('Segoe UI', 12, 'bold'))
        
        style.layout('TButton', [
            ('Button.border', {'sticky': 'nswe', 'border': '1', 'children': [
                ('Button.padding', {'sticky': 'nswe', 'children': [
                    ('Button.label', {'sticky': 'nswe'})
                ]})
            ]})
        ])
        style.layout('TCheckbutton', [
            ('Checkbutton.padding', {'sticky': 'nswe', 'children': [
                ('Checkbutton.indicator', {'side': 'left', 'sticky': ''}),
                ('Checkbutton.label', {'sticky': 'nswe'})
            ]})
        ])
        
        style.map('TButton', 
                  focuscolor=[],
                  foreground=[],
                  background=[])
        style.map('TCheckbutton',
                  focuscolor=[],
                  foreground=[],
                  background=[])
        style.map('TEntry',
                  focuscolor=[],
                  fieldbackground=[])
        style.map('TCombobox',
                  focuscolor=[],
                  foreground=[],
                  fieldbackground=[],
                  selectbackground=[],
                  selectforeground=[])
        style.configure('TNotebook', borderwidth=0)
        style.configure('TNotebook.Tab', focuscolor='', highlightthickness=0, padding=[10, 4])
        style.map('TNotebook.Tab',
              focuscolor=[('focus', '#2a2a2a'), ('selected', '#2a2a2a')],
              bordercolor=[('focus', '#2a2a2a'), ('selected', '#2a2a2a')],
              lightcolor=[('focus', '#2a2a2a'), ('selected', '#2a2a2a')],
              darkcolor=[('focus', '#2a2a2a'), ('selected', '#2a2a2a')])
        
        self.root.option_add('*highlightThickness', 0)
        
        
        try:
            import pywinstyles
            import sys
            version = sys.getwindowsversion()
            
            if version.major == 10 and version.build >= 22000:
                
                pywinstyles.change_header_color(self.root, "#1c1c1c")
                pywinstyles.apply_style(self.root, "optimised")
                
            elif version.major == 10:
                
                pywinstyles.apply_style(self.root, "optimised")
                
        except ImportError:
            pass
        except Exception:
            pass
        self._apply_dark_titlebar()
        
        self.engine = AuditEngine()
        self.proxy_mgr = ProxyManager()
        self.targets: List[str] = []
        self.generated_usernames_file: Optional[str] = None
        self.results_cache: List[Dict[str, Any]] = []
        self.current_bulk_stopped = False
        self.live_export_path: Optional[str] = None
        self.live_jsonl_path: Optional[str] = None
        self.session_id = str(uuid.uuid4())
        self.stat_total = tk.IntVar(value=0)
        self.stat_avail = tk.IntVar(value=0)
        self.stat_rate = tk.StringVar(value="0%")
        self.stat_speed = tk.StringVar(value="0/s")
        self.platform_stats_var = tk.StringVar(value="IG A:0 P:0 T:0 U:0 | GH A:0 P:0 T:0 U:0 | PIN A:0 P:0 T:0 U:0")
        self.platform_counters = {
            "instagram": {"available": 0, "possibly_available": 0, "taken": 0, "unknown": 0, "rate_limit": 0},
            "github": {"available": 0, "possibly_available": 0, "taken": 0, "unknown": 0, "rate_limit": 0},
            "pinterest": {"available": 0, "possibly_available": 0, "taken": 0, "unknown": 0, "rate_limit": 0}
        }
        self.hide_taken = tk.BooleanVar(value=False)
        self.auto_export = tk.BooleanVar(value=False)
        self.use_proxies = tk.BooleanVar(value=settings.get("use_proxies", False))
        self.desktop_notifications = tk.BooleanVar(value=True)
        self.current_theme = tk.StringVar(value="dark")
        self.mode_var = tk.StringVar(value=settings.get("mode", "safe"))
        self.instagram_session_cookie = ""
        self.instagram_session_valid_var = tk.StringVar(value="Session cookie: not checked")
        self.start_time: Optional[float] = None
        self.last_check_time: Optional[float] = None
        self.rate_limit_popup = None
        self._scroll_areas = []
        self.load_icon()
        
        self.setup_shortcuts()
        
        self.build_ui()
        
        self._disable_focus_globally(self.root)
        self._recover_last_session_file()
        
        db.create_session(self.session_id, {
            'platforms': self.get_enabled_platforms(),
            'use_proxies': self.use_proxies.get()
        })
        try:
            self._log_to_console("Username Checker initialized!", "success")
            self._log_to_console(f"Session ID: {self.session_id[:8]}...", "info")
            self._log_startup_health()
        except Exception as e:
            self.logger.exception("ui_start_log_failed")

        self._start_proxy_watcher()

        self.root.after(60000, self.auto_save)
    
    def _disable_focus_globally(self, widget):
        try:
            widget_class = widget.winfo_class()
            allow_focus = widget_class in {"TEntry", "Entry", "Text", "TCombobox"}
            if hasattr(widget, 'configure') and not allow_focus:
                try:
                    widget.configure(takefocus=0)
                except:
                    pass
            if hasattr(widget, 'configure'):
                try:
                    widget.configure(highlightthickness=0)
                except:
                    pass
            for child in widget.winfo_children():
                self._disable_focus_globally(child)
        except:
            pass
    
    def load_icon(self):
        ico_path = os.path.join("assets", "icon.ico")
        if os.path.exists(ico_path):
            try:
                self.root.iconbitmap(ico_path)
                return
            except:
                pass

    def _start_proxy_watcher(self):
        self._proxy_mtime = None
        self.root.after(1000, self._check_proxy_file)

    def _check_proxy_file(self):
        try:
            path = self.proxy_mgr.proxies_file
            if os.path.exists(path):
                mtime = os.path.getmtime(path)
                if self._proxy_mtime is None:
                    self._proxy_mtime = mtime
                elif mtime != self._proxy_mtime:
                    self._proxy_mtime = mtime
                    self.proxy_mgr.load_proxies()
                    self.refresh_proxy_list()
                    Toast.show(self.root, "Proxies file updated, reloaded", "info")
                    try:
                        proxies = list(self.proxy_mgr.proxies)
                        if proxies:
                            t = threading.Thread(
                                target=check_proxies,
                                args=(proxies,),
                                kwargs={
                                    'workers': min(50, max(5, len(proxies)))
                                },
                                daemon=True
                            )
                            t.start()
                    except Exception:
                        self.logger.exception("proxy_background_check_failed")
        except Exception:
            self.logger.exception("proxy_watcher_failed")
        finally:
            self.root.after(2000, self._check_proxy_file)
        paths = ["icon.jpg", "assets/icon.jpg", "image.jpg", "icon.png", "assets/icon.png"]
        for path in paths:
            if os.path.exists(path):
                try:
                    self.root.iconphoto(False, tk.PhotoImage(file=path))
                    break
                except:
                    pass
    
    def setup_shortcuts(self):
        self.root.bind_all('<Control-s>', lambda e: self.export_results())
        self.root.bind_all('<Control-g>', lambda e: self.generate_usernames())
        self.root.bind_all('<Control-r>', lambda e: self.start_bulk())
        self.root.bind_all('<Control-Shift-R>', lambda e: self.stop_audit())
        self.root.bind_all('<Control-q>', lambda e: self.on_closing())
        self.root.bind_all('<F5>', lambda e: self.refresh_ui())
        self.root.bind_all("<MouseWheel>", self._on_global_mousewheel, add="+")
        self.root.bind("<FocusIn>", lambda e: self.root.after(10, self._apply_dark_titlebar), add="+")
        
        tab_bindings = {
            '<Control-1>': 0, '<Control-2>': 1, '<Control-3>': 2,
            '<Control-4>': 3, '<Control-5>': 4, '<Control-6>': 5
        }
        for key, tab_idx in tab_bindings.items():
            self.root.bind_all(key, lambda e, idx=tab_idx: self._select_tab(idx))
        
        self._is_moving = False
        self._suspend_rendering = False
        self._last_minimize_time = 0
        self._last_restore_time = 0
        self._batch_updates = []
        self._batch_timer = None
        
        self.root.bind('<ButtonPress-1>', self._on_drag_start, add=True)
        self.root.bind('<ButtonRelease-1>', self._on_drag_end, add=True)
        self.root.bind('<B1-Motion>', self._on_dragging, add=True)
        self.root.bind('<Unmap>', self._on_minimize, add=True)
        self.root.bind('<Map>', self._on_restore, add=True)

    def _register_scroll_canvas(self, canvas, tab_widget):
        self._scroll_areas.append({"canvas": canvas, "tab": tab_widget})

    def _on_global_mousewheel(self, event):
        try:
            current_tab = self.tab_control.select() if hasattr(self, "tab_control") else None
            kept = []
            for area in self._scroll_areas:
                canvas = area["canvas"]
                if canvas.winfo_exists():
                    kept.append(area)
            self._scroll_areas = kept
            for area in reversed(self._scroll_areas):
                canvas = area["canvas"]
                tab_widget = area["tab"]
                if current_tab and str(tab_widget) != current_tab:
                    continue
                x = canvas.winfo_rootx()
                y = canvas.winfo_rooty()
                w = canvas.winfo_width()
                h = canvas.winfo_height()
                if x <= event.x_root <= x + w and y <= event.y_root <= y + h:
                    canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
                    return "break"
        except Exception:
            pass

    def _bind_combobox_no_blue_selection(self, combo: ttk.Combobox):
        def clear_selection(event=None):
            widget = event.widget if event else combo
            try:
                widget.selection_clear()
            except Exception:
                pass
            return None
        combo.bind("<<ComboboxSelected>>", clear_selection, add="+")
        combo.bind("<FocusIn>", clear_selection, add="+")
        combo.bind("<ButtonRelease-1>", clear_selection, add="+")
    
    def _select_tab(self, idx):
        try:
            self.tab_control.select(idx)
        except:
            pass
    
    def _on_drag_start(self, event):
        if event.y < 40:
            self._is_moving = True
            self._suspend_rendering = True
    
    def _on_dragging(self, event):
        if self._is_moving:
            return "break"
    
    def _on_drag_end(self, event):
        if self._is_moving:
            self._is_moving = False
            self._suspend_rendering = False
            
            self.root.after(50, lambda: self.root.update_idletasks())
    
    def _on_minimize(self, event):
        import time
        now = time.time()
        if now - self._last_minimize_time < 0.1:
            return
        self._last_minimize_time = now
        
        if not self._suspend_rendering:
            self._suspend_rendering = True
            
    
    def _on_restore(self, event):
        import time
        now = time.time()
        if now - self._last_restore_time < 0.1:
            return
        self._last_restore_time = now
        
        if self._suspend_rendering:
            self._suspend_rendering = False
            
            self.root.update_idletasks()
        self.root.after(10, self._apply_dark_titlebar)
    
    def build_ui(self):
        self.create_header()
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 5))
        self.create_tabs(main_container)
        self.create_footer()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def create_header(self):
        header = ttk.Frame(self.root, style='Card.TFrame')
        header.pack(fill=tk.X, padx=10, pady=(10, 5))
        header_content = ttk.Frame(header, padding=8)
        header_content.pack(fill=tk.X)
        left_frame = ttk.Frame(header_content)
        left_frame.pack(side=tk.LEFT)
        title_frame = ttk.Frame(left_frame)
        title_frame.pack(anchor='w')
        
        ttk.Label(
            title_frame,
            text="USERNAME CHECKER",
            font=('Segoe UI', 16, 'bold')
        ).pack(side=tk.LEFT)
        
        ttk.Label(
            left_frame,
            text="Find available usernames across multiple platforms",
            font=('Segoe UI', 10)
        ).pack(anchor='w', pady=(2, 0))
        
        stats_container = ttk.Frame(header_content)
        stats_container.pack(side=tk.RIGHT, padx=10)
        checked_frame = ttk.Frame(stats_container, style='Card.TFrame', padding=8)
        checked_frame.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(
            checked_frame,
            text="CHECKED",
            font=('Segoe UI', 9)
        ).pack()
        
        ttk.Label(
            checked_frame,
            textvariable=self.stat_total,
            font=('Segoe UI', 14, 'bold')
        ).pack()
        
        avail_frame = ttk.Frame(stats_container, style='Card.TFrame', padding=8)
        avail_frame.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(
            avail_frame,
            text="AVAILABLE",
            font=('Segoe UI', 9)
        ).pack()
        
        ttk.Label(
            avail_frame,
            textvariable=self.stat_avail,
            font=('Segoe UI', 14, 'bold')
        ).pack()
        
        rate_frame = ttk.Frame(stats_container, style='Card.TFrame', padding=8)
        rate_frame.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(
            rate_frame,
            text="RATE",
            font=('Segoe UI', 9)
        ).pack()
        
        ttk.Label(
            rate_frame,
            textvariable=self.stat_speed,
            font=('Segoe UI', 14, 'bold')
        ).pack()
    
    def create_tabs(self, parent: tk.Widget):
        
        self.tab_control = ttk.Notebook(parent, padding=5, takefocus=False)
        
        self.tab_bulk = ttk.Frame(self.tab_control, takefocus=False)
        self.tab_monitor = ttk.Frame(self.tab_control, takefocus=False)
        self.tab_proxies = ttk.Frame(self.tab_control, takefocus=False)
        self.tab_settings = ttk.Frame(self.tab_control, takefocus=False)
        self.tab_webhook = ttk.Frame(self.tab_control, takefocus=False)
        self.tab_about = ttk.Frame(self.tab_control, takefocus=False)
        
        self.tab_control.add(self.tab_bulk, text='BULK CHECKER')
        self.tab_control.add(self.tab_monitor, text='MONITOR')
        self.tab_control.add(self.tab_proxies, text='PROXIES')
        self.tab_control.add(self.tab_settings, text='SETTINGS')
        self.tab_control.add(self.tab_webhook, text='WEBHOOK')
        self.tab_control.add(self.tab_about, text='ABOUT')
        
        self.tab_control.pack(fill=tk.BOTH, expand=True, pady=20)
        self.tab_control.rowconfigure(0, weight=1)
        self.tab_control.columnconfigure(0, weight=1)
        
        self._built_tabs = set()
        
        self.build_bulk_tab()
        self._built_tabs.add("bulk")
        
        self.tab_control.bind("<<NotebookTabChanged>>", self._on_tab_changed)

    def _on_tab_changed(self, event=None):
        selected = self.tab_control.nametowidget(self.tab_control.select())
        if selected is self.tab_monitor and "monitor" not in self._built_tabs:
            self.build_monitor_tab()
            self._built_tabs.add("monitor")
            return
        if selected is self.tab_proxies and "proxies" not in self._built_tabs:
            self.build_proxies_tab()
            self._built_tabs.add("proxies")
            return
        if selected is self.tab_settings and "settings" not in self._built_tabs:
            self.build_settings_tab()
            self._built_tabs.add("settings")
            return
        if selected is self.tab_webhook and "webhook" not in self._built_tabs:
            self.build_webhook_tab()
            self._built_tabs.add("webhook")
            return
        if selected is self.tab_about and "about" not in self._built_tabs:
            self.build_about_tab()
            self._built_tabs.add("about")
    
    def build_bulk_tab(self):
        container = ttk.Frame(self.tab_bulk)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        paned = tk.PanedWindow(container, orient=tk.HORIZONTAL, sashwidth=4, sashrelief=tk.FLAT, bg='#1c1c1c', bd=0, relief=tk.FLAT)
        paned.pack(fill=tk.BOTH, expand=True)

        sidebar_container = tk.Frame(paned, width=300, bg='#1c1c1c')
        sidebar_container.pack_propagate(False)
        canvas = tk.Canvas(sidebar_container, bg='#1c1c1c', highlightthickness=0, takefocus=0, width=300)
        scrollbar = ttk.Scrollbar(sidebar_container, orient="vertical", command=canvas.yview)
        sidebar = ttk.Frame(canvas)

        sidebar.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=sidebar, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._register_scroll_canvas(canvas, self.tab_bulk)
        config_frame = ttk.Frame(sidebar, style='Card.TFrame')
        config_frame.pack(fill=tk.X, pady=(0, 5))
        
        config_content = ttk.Frame(config_frame, padding=8)
        config_content.pack(fill=tk.X)
        
        ttk.Label(
            config_content,
            text="CONFIGURATION",
            font=('Segoe UI', 13, 'bold')
        ).pack(anchor='w', pady=(0, 15))
        
        ttk.Label(
            config_content,
            text="Platforms to Check",
            font=('Segoe UI', 11, 'bold')
        ).pack(anchor='w', pady=(0, 10))
        
        self.platform_vars = {
            "pinterest": tk.BooleanVar(value=settings.get("platforms.pinterest", True)),
            "instagram": tk.BooleanVar(value=settings.get("platforms.instagram", True)),
            "github": tk.BooleanVar(value=settings.get("platforms.github", True))
        }
        
        for platform, var in self.platform_vars.items():
            ttk.Checkbutton(
                config_content,
                text=f"{platform.title()}",
                variable=var,
                style='Switch.TCheckbutton'
            ).pack(anchor='w', pady=5, padx=5)
        
        ttk.Separator(config_content, orient='horizontal').pack(fill=tk.X, pady=15)
        
        ttk.Label(
            config_content,
            text="Generation Settings",
            font=('Segoe UI', 11, 'bold')
        ).pack(anchor='w', pady=(0, 10))
        
        ttk.Label(
            config_content,
            text="Username Count"
        ).pack(anchor='w')
        
        self.count_entry = ttk.Entry(config_content, takefocus=False)
        self.count_entry.pack(fill=tk.X, pady=(5, 10))
        self.count_entry.insert(0, "100")
        
        ttk.Label(
            config_content,
            text="Username Length"
        ).pack(anchor='w')
        
        self.length_entry = ttk.Entry(config_content, takefocus=False)
        self.length_entry.pack(fill=tk.X, pady=(5, 10))
        self.length_entry.insert(0, "4")

        ttk.Label(
            config_content,
            text="Generation Profile"
        ).pack(anchor='w')

        initial_generation_profile = (settings.get("generation_profile", "selected") or "selected").strip().lower()
        if initial_generation_profile == "auto":
            initial_generation_profile = "selected"
        if initial_generation_profile not in {"selected", "github", "pinterest", "instagram"}:
            initial_generation_profile = "selected"
        self.generation_profile_var = tk.StringVar(value=initial_generation_profile)
        self.generation_profile_combo = ttk.Combobox(
            config_content,
            textvariable=self.generation_profile_var,
            values=["selected", "github", "pinterest", "instagram"],
            state='readonly',
            takefocus=False
        )
        self.generation_profile_combo.pack(fill=tk.X, pady=(5, 10))
        self._bind_combobox_no_blue_selection(self.generation_profile_combo)

        ttk.Label(
            config_content,
            text="selected = auto only when 1 platform is enabled",
            font=('Segoe UI', 9),
            foreground='gray'
        ).pack(anchor='w', pady=(0, 8))
        
        filters_frame = ttk.Frame(sidebar, style='Card.TFrame')
        filters_frame.pack(fill=tk.X, pady=(0, 5))
        
        filters_content = ttk.Frame(filters_frame, padding=8)
        filters_content.pack(fill=tk.X)
        
        ttk.Label(
            filters_content,
            text="FILTERS",
            font=('Segoe UI', 13, 'bold')
        ).pack(anchor='w', pady=(0, 15))
        
        ttk.Checkbutton(
            filters_content,
            text="Hide Taken Results",
            variable=self.hide_taken,
            style='Switch.TCheckbutton'
        ).pack(anchor='w', pady=5)
        
        ttk.Checkbutton(
            filters_content,
            text="Use Proxies",
            variable=self.use_proxies,
            style='Switch.TCheckbutton'
        ).pack(anchor='w', pady=5)
        
        ttk.Checkbutton(
            filters_content,
            text="Auto-export available",
            variable=self.auto_export,
            style='Switch.TCheckbutton'
        ).pack(anchor='w', pady=5)
        
        actions_frame = ttk.Frame(sidebar)
        actions_frame.pack(fill=tk.X)
        
        ttk.Button(
            actions_frame,
            text="Generate list",
            command=self.generate_usernames
        ).pack(fill=tk.X, pady=2)
        
        ttk.Button(
            actions_frame,
            text="Import file",
            command=self.import_usernames
        ).pack(fill=tk.X, pady=2)
        
        self.bulk_start_btn = ttk.Button(
            actions_frame,
            text="Start checking",
            command=self.start_bulk,
            style='Accent.TButton'
        )
        self.bulk_start_btn.pack(fill=tk.X, pady=2)
        
        ttk.Button(
            actions_frame,
            text="Stop",
            command=self.stop_audit
        ).pack(fill=tk.X, pady=2)
        
        ttk.Button(
            actions_frame,
            text="Export results",
            command=self.export_results
        ).pack(fill=tk.X, pady=2)
        
        ttk.Button(
            actions_frame,
            text="Recheck possibly",
            command=self.recheck_possibly_available
        ).pack(fill=tk.X, pady=2)
        
        paned.add(sidebar_container)

        main_area = tk.Frame(paned, bg='#1c1c1c')
        paned.add(main_area)
        progress_frame = ttk.Frame(main_area)
        progress_frame.pack(fill=tk.X, pady=(0, 5))
        
        progress_info = ttk.Frame(progress_frame)
        progress_info.pack(fill=tk.X, pady=(0, 8))
        
        self.progress_label = ttk.Label(
            progress_info,
            text="Ready to check usernames"
        )
        self.progress_label.pack(side=tk.LEFT)
        
        self.progress_percent = ttk.Label(
            progress_info,
            text="0%",
            font=('Segoe UI', 11, 'bold')
        )
        self.progress_percent.pack(side=tk.RIGHT)
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress_bar.pack(fill=tk.X)
        self.progress_bar['value'] = 0
        
        console_frame = ttk.Frame(main_area, style='Card.TFrame')
        console_frame.pack(fill=tk.BOTH, expand=True)
        
        console_content = ttk.Frame(console_frame, padding=8)
        console_content.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(
            console_content,
            text="RESULTS LOG",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(0, 5))
        
        console_scroll_frame = ttk.Frame(console_content)
        console_scroll_frame.pack(fill=tk.BOTH, expand=True)
        
        self.console = tk.Text(
            console_scroll_frame,
            wrap=tk.WORD,
            height=8,
            font=('Consolas', 10),
            bg='#1c1c1c',
            fg='#ffffff',
            insertbackground='#ffffff',
            relief='flat',
            borderwidth=0,
            highlightthickness=0,
            takefocus=0
        )
        scrollbar = ttk.Scrollbar(console_scroll_frame, command=self.console.yview)
        self.console.configure(yscrollcommand=scrollbar.set)
        
        self.console.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.console.tag_config("success", foreground="#22c55e", font=('Consolas', 11, 'bold'))
        self.console.tag_config("fail", foreground="#ef4444")
        self.console.tag_config("info", foreground="#06b6d4")
        self.console.tag_config("warning", foreground="#f59e0b")
        
        self.console.config(state="disabled")
    
    def build_monitor_tab(self):
        container = ttk.Frame(self.tab_monitor)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        config_frame = ttk.Frame(container, style='Card.TFrame')
        config_frame.pack(fill=tk.X, pady=(0, 5))
        
        config_content = ttk.Frame(config_frame, padding=10)
        config_content.pack(fill=tk.X)
        
        ttk.Label(
            config_content,
            text="MONITOR CONFIGURATION",
            font=('Segoe UI', 13, 'bold')
        ).pack(anchor='w', pady=(0, 15))
        
        ttk.Label(
            config_content,
            text="Target Username",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(0, 8))
        
        self.monitor_target_entry = ttk.Entry(config_content, takefocus=False)
        self.monitor_target_entry.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(
            config_content,
            text="Check Interval (seconds)",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(0, 8))
        
        self.monitor_interval_entry = ttk.Entry(config_content, takefocus=False)
        self.monitor_interval_entry.pack(fill=tk.X, pady=(0, 20))
        self.monitor_interval_entry.insert(0, "60")
        
        self.monitor_btn = ttk.Button(
            config_content,
            text="Start monitor",
            command=self.start_monitor,
            style='Accent.TButton'
        )
        self.monitor_btn.pack(fill=tk.X)
        log_frame = ttk.Frame(container, style='Card.TFrame')
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        log_content = ttk.Frame(log_frame, padding=8)
        log_content.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(
            log_content,
            text="MONITOR LOG",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(0, 5))
        
        log_scroll_frame = ttk.Frame(log_content)
        log_scroll_frame.pack(fill=tk.BOTH, expand=True)
        
        self.monitor_console = tk.Text(log_scroll_frame, wrap=tk.WORD, height=6, font=('Consolas', 10),
                                      bg='#1c1c1c', fg='#ffffff', insertbackground='#ffffff',
                                      relief='flat', borderwidth=0, highlightthickness=0, takefocus=0)
        scrollbar = ttk.Scrollbar(log_scroll_frame, command=self.monitor_console.yview)
        self.monitor_console.configure(yscrollcommand=scrollbar.set)
        
        self.monitor_console.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.monitor_console.config(state="disabled")
    
    def build_proxies_tab(self):
        container = ttk.Frame(self.tab_proxies)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        proxy_frame = ttk.Frame(container, style='Card.TFrame')
        proxy_frame.pack(fill=tk.BOTH, expand=True)
        
        proxy_content = ttk.Frame(proxy_frame, padding=8)
        proxy_content.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(
            proxy_content,
            text="PROXY MANAGER",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(0, 8))
        
        tree_frame = ttk.Frame(proxy_content)
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        
        columns = ('proxy', 'status', 'speed')
        self.proxy_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=6, takefocus=0)
        self.proxy_tree.heading('proxy', text='Proxy')
        self.proxy_tree.heading('status', text='Status')
        self.proxy_tree.heading('speed', text='Speed')
        self.proxy_tree.column('proxy', width=400)
        self.proxy_tree.column('status', width=100)
        self.proxy_tree.column('speed', width=80)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.proxy_tree.yview)
        self.proxy_tree.configure(yscroll=scrollbar.set)
        self.proxy_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.proxy_tree.tag_configure('good', foreground='#00ff00')
        self.proxy_tree.tag_configure('bad', foreground='#ff0000')
        add_frame = ttk.Frame(proxy_content)
        add_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.proxy_entry = ttk.Entry(add_frame, takefocus=False)
        self.proxy_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.proxy_entry.insert(0, "host:port or user:pass@host:port")
        
        ttk.Button(
            add_frame,
            text="Add",
            command=self.add_proxy,
            style='Accent.TButton'
        ).pack(side=tk.LEFT)
        
        actions = ttk.Frame(proxy_content)
        actions.pack(fill=tk.X)
        
        ttk.Button(
            actions,
            text="Remove",
            command=self.remove_proxy
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            actions,
            text="Check all",
            command=self.check_proxies,
            style='Accent.TButton'
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            actions,
            text="Remove bad",
            command=self.remove_bad_proxies
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            actions,
            text="Export",
            command=self.export_proxies
        ).pack(side=tk.LEFT, padx=2)
        
        self.proxy_stats_label = ttk.Label(
            proxy_content,
            text="Total: 0 | Good: 0 | Bad: 0",
            font=('Segoe UI', 11, 'bold')
        )
        self.proxy_stats_label.pack(pady=(10, 0))
        
        self.refresh_proxy_list()
    
    def build_settings_tab(self):
        container = ttk.Frame(self.tab_settings)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        canvas = tk.Canvas(container, bg="#1c1c1c", highlightthickness=0, takefocus=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        content_root = ttk.Frame(canvas)

        content_root.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        window_id = canvas.create_window((0, 0), window=content_root, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._register_scroll_canvas(canvas, self.tab_settings)
        container.bind("<Configure>", lambda e: canvas.itemconfig(window_id, width=e.width - 16))
        
        instagram_frame = ttk.Frame(content_root, style='Card.TFrame')
        instagram_frame.pack(fill=tk.X, pady=(0, 20))
        
        instagram_content = ttk.Frame(instagram_frame, padding=20)
        instagram_content.pack(fill=tk.X)
        
        ttk.Label(
            instagram_content,
            text="INSTAGRAM SESSION COOKIE (OPTIONAL)",
            font=('Segoe UI', 13, 'bold')
        ).pack(anchor='w', pady=(0, 8))
        
        ttk.Label(
            instagram_content,
            text="For better accuracy in verifications, insert an Instagram session cookie.",
            font=('Segoe UI', 11),
            foreground="#FFA500"
        ).pack(anchor='w', pady=(0, 5))
        
        ttk.Label(
            instagram_content,
            text="How to get: Dev Tools (F12) > Application > Cookies > instagram.com > sessionid",
            font=('Segoe UI', 10),
            foreground="#888888"
        ).pack(anchor='w', pady=(0, 10))
        
        self.instagram_cookie_entry = ttk.Entry(instagram_content, show="*", takefocus=False)
        self.instagram_cookie_entry.pack(fill=tk.X, pady=(0, 10))
        self.instagram_cookie_entry.bind('<KeyRelease>', lambda e: self._update_instagram_cookie())
        ttk.Button(
            instagram_content,
            text="Validate session",
            command=self._validate_instagram_session,
            style='Accent.TButton'
        ).pack(anchor='w', pady=(0, 8))
        ttk.Label(
            instagram_content,
            textvariable=self.instagram_session_valid_var,
            font=('Segoe UI', 9)
        ).pack(anchor='w', pady=(0, 8))
        
        ttk.Label(
            instagram_content,
            text="Note: Cookie is ONLY stored in RAM. Disappears when you close the program!",
            font=('Segoe UI', 10, 'bold'),
            foreground="#FFD700"
        ).pack(anchor='w', pady=(0, 15))
        
        ttk.Separator(instagram_content, orient='horizontal').pack(fill=tk.X, pady=15)
        
        general_frame = ttk.Frame(content_root, style='Card.TFrame')
        general_frame.pack(fill=tk.X, pady=(0, 20))
        
        general_content = ttk.Frame(general_frame, padding=20)
        general_content.pack(fill=tk.X)
        
        ttk.Label(
            general_content,
            text="GENERAL SETTINGS",
            font=('Segoe UI', 13, 'bold')
        ).pack(anchor='w', pady=(0, 15))
        

        ttk.Label(
            general_content,
            text="Thread Count (Concurrent Checks)",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(0, 8))

        self.threads_entry = ttk.Entry(general_content, takefocus=False)
        self.threads_entry.pack(fill=tk.X, pady=(0, 8))
        self.threads_entry.insert(0, str(settings.get("threads", 10)))

        ttk.Label(
            general_content,
            text="Mode",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(8, 4))
        self.mode_combo = ttk.Combobox(
            general_content,
            textvariable=self.mode_var,
            values=["safe", "fast"],
            state='readonly',
            width=16,
            takefocus=False
        )
        self.mode_combo.pack(anchor='w', pady=(0, 8))

        ttk.Label(
            general_content,
            text="Instagram Check Delay (seconds)",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(10, 4))

        delay_frame = ttk.Frame(general_content)
        delay_frame.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(delay_frame, text="Min:").pack(side=tk.LEFT)
        self.jitter_min_entry = ttk.Entry(delay_frame, width=6, takefocus=False)
        self.jitter_min_entry.pack(side=tk.LEFT, padx=(2, 10))
        self.jitter_min_entry.insert(0, str(settings.get("jitter_min", 0.5)))

        ttk.Label(delay_frame, text="Max:").pack(side=tk.LEFT)
        self.jitter_max_entry = ttk.Entry(delay_frame, width=6, takefocus=False)
        self.jitter_max_entry.pack(side=tk.LEFT, padx=(2, 10))
        self.jitter_max_entry.insert(0, str(settings.get("jitter_max", 1.5)))

        ttk.Label(
            general_content,
            text="Recommended: Min 0.5s, Max 1.5s. Lower values = faster, but higher risk of rate limit.",
            font=('Segoe UI', 9),
            foreground="#FFA500"
        ).pack(anchor='w', pady=(0, 10))

        def save_jitter_settings(*args):
            try:
                min_val = float(self.jitter_min_entry.get())
                max_val = float(self.jitter_max_entry.get())
                if min_val < 0: min_val = 0
                if max_val < min_val: max_val = min_val
                settings.set("jitter_min", min_val)
                settings.set("jitter_max", max_val)
            except Exception:
                pass
        self.jitter_min_entry.bind('<FocusOut>', save_jitter_settings)
        self.jitter_max_entry.bind('<FocusOut>', save_jitter_settings)
        
        ttk.Checkbutton(
            general_content,
            text="Enable desktop notifications",
            variable=self.desktop_notifications,
            style='Switch.TCheckbutton'
        ).pack(anchor='w', pady=10)

        ttk.Separator(general_content, orient='horizontal').pack(fill=tk.X, pady=12)

        ttk.Label(
            general_content,
            text="USERNAME RULES BY PLATFORM",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(0, 8))

        rules_container = ttk.Frame(general_content)
        rules_container.pack(fill=tk.X, pady=(0, 8))
        rules_container.columnconfigure(0, weight=1)
        rules_container.columnconfigure(1, weight=1)
        rules_container.columnconfigure(2, weight=1)

        github_rules = settings.get("username_rules.github", {}) or {}
        pinterest_rules = settings.get("username_rules.pinterest", {}) or {}
        instagram_rules = settings.get("username_rules.instagram", {}) or {}

        github_frame = ttk.Frame(rules_container, style='Card.TFrame', padding=10)
        github_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ttk.Label(
            github_frame,
            text="GitHub",
            font=('Segoe UI', 11, 'bold')
        ).pack(anchor='w', pady=(0, 8))

        gh_len_frame = ttk.Frame(github_frame)
        gh_len_frame.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(gh_len_frame, text="Min").pack(side=tk.LEFT)
        self.gh_min_entry = ttk.Entry(gh_len_frame, width=6, takefocus=False)
        self.gh_min_entry.pack(side=tk.LEFT, padx=(4, 10))
        self.gh_min_entry.insert(0, str(github_rules.get("min_length", 1)))
        ttk.Label(gh_len_frame, text="Max").pack(side=tk.LEFT)
        self.gh_max_entry = ttk.Entry(gh_len_frame, width=6, takefocus=False)
        self.gh_max_entry.pack(side=tk.LEFT, padx=(4, 0))
        self.gh_max_entry.insert(0, str(github_rules.get("max_length", 39)))

        self.gh_allow_hyphen_var = tk.BooleanVar(value=github_rules.get("allow_hyphen", True))
        self.gh_allow_underscore_var = tk.BooleanVar(value=github_rules.get("allow_underscore", False))
        self.gh_allow_dot_var = tk.BooleanVar(value=github_rules.get("allow_dot", False))
        self.gh_forbid_leading_hyphen_var = tk.BooleanVar(value=github_rules.get("forbid_leading_hyphen", True))
        self.gh_forbid_trailing_hyphen_var = tk.BooleanVar(value=github_rules.get("forbid_trailing_hyphen", True))
        self.gh_forbid_double_hyphen_var = tk.BooleanVar(value=github_rules.get("forbid_double_hyphen", True))

        ttk.Checkbutton(github_frame, text="Allow hyphen (-)", variable=self.gh_allow_hyphen_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(github_frame, text="Allow underscore (_)", variable=self.gh_allow_underscore_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(github_frame, text="Allow dot (.)", variable=self.gh_allow_dot_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(github_frame, text="Block leading hyphen", variable=self.gh_forbid_leading_hyphen_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(github_frame, text="Block trailing hyphen", variable=self.gh_forbid_trailing_hyphen_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(github_frame, text="Block double hyphen (--)", variable=self.gh_forbid_double_hyphen_var, style='Switch.TCheckbutton').pack(anchor='w')

        pinterest_frame = ttk.Frame(rules_container, style='Card.TFrame', padding=10)
        pinterest_frame.grid(row=0, column=1, sticky="nsew", padx=6)
        ttk.Label(
            pinterest_frame,
            text="Pinterest",
            font=('Segoe UI', 11, 'bold')
        ).pack(anchor='w', pady=(0, 8))

        pin_len_frame = ttk.Frame(pinterest_frame)
        pin_len_frame.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(pin_len_frame, text="Min").pack(side=tk.LEFT)
        self.pin_min_entry = ttk.Entry(pin_len_frame, width=6, takefocus=False)
        self.pin_min_entry.pack(side=tk.LEFT, padx=(4, 10))
        self.pin_min_entry.insert(0, str(pinterest_rules.get("min_length", 3)))
        ttk.Label(pin_len_frame, text="Max").pack(side=tk.LEFT)
        self.pin_max_entry = ttk.Entry(pin_len_frame, width=6, takefocus=False)
        self.pin_max_entry.pack(side=tk.LEFT, padx=(4, 0))
        self.pin_max_entry.insert(0, str(pinterest_rules.get("max_length", 30)))

        self.pin_allow_hyphen_var = tk.BooleanVar(value=pinterest_rules.get("allow_hyphen", True))
        self.pin_allow_underscore_var = tk.BooleanVar(value=pinterest_rules.get("allow_underscore", True))
        self.pin_allow_dot_var = tk.BooleanVar(value=pinterest_rules.get("allow_dot", True))
        self.pin_forbid_numeric_only_var = tk.BooleanVar(value=pinterest_rules.get("forbid_numeric_only", True))

        ttk.Checkbutton(pinterest_frame, text="Allow hyphen (-)", variable=self.pin_allow_hyphen_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(pinterest_frame, text="Allow underscore (_)", variable=self.pin_allow_underscore_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(pinterest_frame, text="Allow dot (.)", variable=self.pin_allow_dot_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(pinterest_frame, text="Block numeric-only usernames", variable=self.pin_forbid_numeric_only_var, style='Switch.TCheckbutton').pack(anchor='w')

        instagram_frame_rules = ttk.Frame(rules_container, style='Card.TFrame', padding=10)
        instagram_frame_rules.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        ttk.Label(
            instagram_frame_rules,
            text="Instagram",
            font=('Segoe UI', 11, 'bold')
        ).pack(anchor='w', pady=(0, 8))

        ig_len_frame = ttk.Frame(instagram_frame_rules)
        ig_len_frame.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(ig_len_frame, text="Min").pack(side=tk.LEFT)
        self.ig_min_entry = ttk.Entry(ig_len_frame, width=6, takefocus=False)
        self.ig_min_entry.pack(side=tk.LEFT, padx=(4, 10))
        self.ig_min_entry.insert(0, str(instagram_rules.get("min_length", 1)))
        ttk.Label(ig_len_frame, text="Max").pack(side=tk.LEFT)
        self.ig_max_entry = ttk.Entry(ig_len_frame, width=6, takefocus=False)
        self.ig_max_entry.pack(side=tk.LEFT, padx=(4, 0))
        self.ig_max_entry.insert(0, str(instagram_rules.get("max_length", 30)))

        self.ig_allow_underscore_var = tk.BooleanVar(value=instagram_rules.get("allow_underscore", True))
        self.ig_allow_dot_var = tk.BooleanVar(value=instagram_rules.get("allow_dot", True))
        self.ig_forbid_numeric_only_var = tk.BooleanVar(value=instagram_rules.get("forbid_numeric_only", True))
        self.ig_forbid_leading_dot_var = tk.BooleanVar(value=instagram_rules.get("forbid_leading_dot", True))
        self.ig_forbid_trailing_dot_var = tk.BooleanVar(value=instagram_rules.get("forbid_trailing_dot", True))
        self.ig_forbid_consecutive_dots_var = tk.BooleanVar(value=instagram_rules.get("forbid_consecutive_dots", True))

        ttk.Checkbutton(instagram_frame_rules, text="Allow underscore (_)", variable=self.ig_allow_underscore_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(instagram_frame_rules, text="Allow dot (.)", variable=self.ig_allow_dot_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(instagram_frame_rules, text="Block numeric-only usernames", variable=self.ig_forbid_numeric_only_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(instagram_frame_rules, text="Block leading dot", variable=self.ig_forbid_leading_dot_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(instagram_frame_rules, text="Block trailing dot", variable=self.ig_forbid_trailing_dot_var, style='Switch.TCheckbutton').pack(anchor='w')
        ttk.Checkbutton(instagram_frame_rules, text="Block double dots (..)", variable=self.ig_forbid_consecutive_dots_var, style='Switch.TCheckbutton').pack(anchor='w')
        
        ttk.Separator(general_content, orient='horizontal').pack(fill=tk.X, pady=20)
        
        ttk.Label(
            general_content,
            text="Application Theme",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(0, 8))
        
        theme_frame = ttk.Frame(general_content)
        theme_frame.pack(fill=tk.X, pady=(0, 20))
        
        self.theme_var = tk.StringVar(value=self.theme_manager.get_current_theme())
        
        theme_keys = list(self.theme_manager.THEMES.keys())
        
        self.theme_combo = ttk.Combobox(
            theme_frame,
            textvariable=self.theme_var,
            values=theme_keys,
            state='readonly',
            width=30,
            takefocus=False
        )
        self.theme_combo.pack(side=tk.LEFT, padx=(0, 10))
        self.theme_combo.bind('<<ComboboxSelected>>', self.change_theme)
        
        ttk.Button(
            theme_frame,
            text="Toggle Dark/Light",
            command=self.toggle_theme_mode
        ).pack(side=tk.LEFT)
        ttk.Button(
            general_content,
            text="Save settings",
            command=self.save_settings,
            style='Accent.TButton'
        ).pack(fill=tk.X, pady=(20, 0))
    
    def _create_clickable_link(self, parent, text, url, padding=(0, 0)):
        link_label = tk.Label(
            parent,
            text=text,
            font=('Segoe UI', 11),
            fg="#0066cc",
            cursor="hand2"
        )
        link_label.pack(anchor='w', pady=padding)
        
        def on_enter(e):
            link_label.config(fg="#0052a3", relief=tk.SUNKEN)
        
        def on_leave(e):
            link_label.config(fg="#0066cc", relief=tk.FLAT)
        
        def on_click(e):
            webbrowser.open(url)
        
        link_label.bind("<Enter>", on_enter)
        link_label.bind("<Leave>", on_leave)
        link_label.bind("<Button-1>", on_click)

    def build_webhook_tab(self):
        container = ttk.Frame(self.tab_webhook)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        canvas = tk.Canvas(container, bg="#1c1c1c", highlightthickness=0, takefocus=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        content_root = ttk.Frame(canvas)
        content_root.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        window_id = canvas.create_window((0, 0), window=content_root, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._register_scroll_canvas(canvas, self.tab_webhook)
        container.bind("<Configure>", lambda e: canvas.itemconfig(window_id, width=e.width - 16))
        webhook_frame = ttk.Frame(content_root, style='Card.TFrame')
        webhook_frame.pack(fill=tk.X, pady=(0, 20))
        
        webhook_content = ttk.Frame(webhook_frame, padding=20)
        webhook_content.pack(fill=tk.X)
        
        ttk.Label(
            webhook_content,
            text="DISCORD WEBHOOK",
            font=('Segoe UI', 13, 'bold')
        ).pack(anchor='w', pady=(0, 15))
        
        ttk.Label(
            webhook_content,
            text="Discord Webhook URL",
            font=('Segoe UI', 12, 'bold')
        ).pack(anchor='w', pady=(0, 8))
        
        self.webhook_entry = ttk.Entry(webhook_content, takefocus=True, state="normal")
        self.webhook_entry.pack(fill=tk.X, pady=(0, 10))
        self.webhook_entry.configure(cursor="xterm")
        self.webhook_entry.bind("<Button-1>", lambda e: (self.webhook_entry.focus_force(), "break"))
        self.webhook_entry.bind("<FocusIn>", lambda e: self.webhook_entry.icursor(tk.END))
        self.webhook_entry.bind("<FocusIn>", lambda e: self.webhook_entry.configure(state="normal"), add="+")
        self.webhook_entry.insert(0, "https://discord.com/api/webhooks/...")
        current_webhook = settings.get("webhook_url", "")
        if current_webhook:
            self.webhook_entry.delete(0, tk.END)
            self.webhook_entry.insert(0, current_webhook)
        
        ttk.Label(
            webhook_content,
            text="Send notifications when available usernames are found",
            font=('Segoe UI', 11),
            foreground='gray'
        ).pack(anchor='w')
        
        ttk.Button(
            webhook_content,
            text="Save webhook",
            command=self.save_settings,
            style='Accent.TButton'
        ).pack(fill=tk.X, pady=(15, 0))
        ttk.Button(
            webhook_content,
            text="Test webhook",
            command=self.test_webhook,
            style='Accent.TButton'
        ).pack(fill=tk.X, pady=(6, 0))

    def build_about_tab(self):
        container = ttk.Frame(self.tab_about)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        canvas = tk.Canvas(container, bg="#1c1c1c", highlightthickness=0, takefocus=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        content_root = ttk.Frame(canvas)
        content_root.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        window_id = canvas.create_window((0, 0), window=content_root, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._register_scroll_canvas(canvas, self.tab_about)
        container.bind("<Configure>", lambda e: canvas.itemconfig(window_id, width=e.width - 16))
        about_frame = ttk.Frame(content_root, style='Card.TFrame')
        about_frame.pack(fill=tk.X)
        
        about_content = ttk.Frame(about_frame, padding=20)
        about_content.pack(fill=tk.X)
        
        ttk.Label(
            about_content,
            text="ABOUT",
            font=('Segoe UI', 13, 'bold')
        ).pack(anchor='w', pady=(0, 15))
        
        ttk.Label(
            about_content,
            text="Username Checker v1.0.6",
            font=('Segoe UI', 14, 'bold')
        ).pack(anchor='w')
        
        ttk.Label(
            about_content,
            text="A modern tool for checking username availability across multiple platforms.",
            font=('Segoe UI', 11),
            wraplength=800,
            justify=tk.LEFT
        ).pack(anchor='w', pady=(5, 15))
        
        self._create_clickable_link(about_content, "Discord: 6963", "https://discord.com/users/6963")
        self._create_clickable_link(about_content, "Telegram: @win_or_cry", "https://t.me/win_or_cry")
        self._create_clickable_link(about_content, "GitHub: @me2", "https://github.com/me2", padding=(0, 15))
        
        ttk.Label(
            about_content,
            text="Made by Vtk",
            font=('Segoe UI', 11, 'bold')
        ).pack(anchor='w', pady=(0, 15))
        
        shortcuts_text = "Keyboard Shortcuts: Ctrl+G (Generate) | Ctrl+R (Run) | Ctrl+S (Export) | Ctrl+Q (Quit) | Ctrl+1/2/3/4/5/6 (Tabs) | F5 (Refresh)"
        ttk.Label(
            about_content,
            text=shortcuts_text,
            font=('Consolas', 10),
            wraplength=800,
            justify=tk.LEFT
        ).pack(anchor='w')
    
    def create_footer(self):
        footer = ttk.Frame(self.root, style='Card.TFrame')
        footer.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=(0, 5))
        
        footer_content = ttk.Frame(footer, padding=5)
        footer_content.pack(fill=tk.X)
        self.status_label = ttk.Label(
            footer_content,
            text="System Ready",
            font=('Segoe UI', 10)
        )
        self.status_label.pack(side=tk.LEFT, padx=8)
        speed_frame = ttk.Frame(footer_content)
        speed_frame.pack(side=tk.LEFT, padx=8)
        
        ttk.Label(
            speed_frame,
            text="",
            font=('Segoe UI', 10)
        ).pack(side=tk.LEFT)
        
        ttk.Label(
            speed_frame,
            textvariable=self.stat_speed,
            font=('Segoe UI', 10)
        ).pack(side=tk.LEFT)
        
        ttk.Label(
            footer_content,
            text="v1.0.6",
            font=('Segoe UI', 9)
        ).pack(side=tk.RIGHT, padx=8)
        ttk.Label(
            footer_content,
            textvariable=self.platform_stats_var,
            font=('Consolas', 9)
        ).pack(side=tk.RIGHT, padx=8)

    @staticmethod
    def _to_bool(value, default):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"1", "true", "yes", "on"}:
                return True
            if lowered in {"0", "false", "no", "off"}:
                return False
        return default

    @staticmethod
    def _to_int(value, default):
        try:
            return int(value)
        except Exception:
            return default

    def _get_generation_profile(self) -> str:
        value = (self.generation_profile_var.get() if hasattr(self, "generation_profile_var") else "selected") or "selected"
        profile = value.strip().lower()
        if profile not in {"selected", "github", "pinterest", "instagram"}:
            return "selected"
        return profile

    def _resolve_generation_platforms(self):
        profile = self._get_generation_profile()
        if profile == "selected":
            selected = [p for p in self.get_enabled_platforms() if p in {"github", "pinterest", "instagram"}]
            if not selected:
                return None, "Enable at least one platform or choose a fixed generation profile."
            if len(selected) == 1:
                return selected, None
            return None, "Choose a fixed Generation Profile (GitHub/Pinterest/Instagram) to generate separately."
        return [profile], None

    def _get_platform_generation_rules(self, platform: str):
        chars = set(string.ascii_lowercase + string.digits)
        min_len = 1
        max_len = 39

        if platform == "github":
            data = settings.get("username_rules.github", {}) or {}
            min_len = max(1, self._to_int(data.get("min_length"), 1))
            max_len = max(min_len, self._to_int(data.get("max_length"), 39))
            if self._to_bool(data.get("allow_hyphen"), True):
                chars.add("-")
        elif platform == "pinterest":
            data = settings.get("username_rules.pinterest", {}) or {}
            min_len = max(1, self._to_int(data.get("min_length"), 3))
            max_len = max(min_len, self._to_int(data.get("max_length"), 30))
            if self._to_bool(data.get("allow_hyphen"), True):
                chars.add("-")
            if self._to_bool(data.get("allow_underscore"), True):
                chars.add("_")
            if self._to_bool(data.get("allow_dot"), True):
                chars.add(".")
        elif platform == "instagram":
            data = settings.get("username_rules.instagram", {}) or {}
            min_len = max(1, self._to_int(data.get("min_length"), 1))
            max_len = max(min_len, self._to_int(data.get("max_length"), 30))
            if self._to_bool(data.get("allow_underscore"), True):
                chars.add("_")
            if self._to_bool(data.get("allow_dot"), True):
                chars.add(".")
        return {
            "min_length": min_len,
            "max_length": max_len,
            "chars": chars
        }

    def _is_valid_for_generation_platform(self, platform: str, username: str) -> bool:
        if platform == "github":
            return self.engine.validator.check_github(username)
        if platform == "pinterest":
            return self.engine.validator.check_pinterest(username)
        if platform == "instagram":
            return self.engine.validator.check_instagram(username)
        return False

    @staticmethod
    def _index_to_username(index: int, char_list: List[str], length: int) -> str:
        base = len(char_list)
        chars = []
        value = index
        for _ in range(length):
            chars.append(char_list[value % base])
            value //= base
        return "".join(reversed(chars))

    def _get_generation_file_path(self, platforms: List[str]) -> str:
        profile = "selected"
        if len(platforms) == 1 and platforms[0] in {"github", "pinterest", "instagram"}:
            profile = platforms[0]
        return os.path.join(CACHE_DIR, f"usernames_{profile}.txt")

    def _save_generated_usernames_file(self, platforms: List[str]):
        try:
            self._cleanup_generated_usernames_file()
            path = self._get_generation_file_path(platforms)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                for username in self.targets:
                    f.write(username + "\n")
            self.generated_usernames_file = path
            self._log_to_console(f"Temporary list file: {path}", "info")
        except Exception:
            self.logger.exception("generated_usernames_file_save_failed")

    def _cleanup_generated_usernames_file(self):
        try:
            if self.generated_usernames_file and os.path.exists(self.generated_usernames_file):
                os.remove(self.generated_usernames_file)
        except Exception:
            self.logger.exception("generated_usernames_file_cleanup_failed")
        finally:
            self.generated_usernames_file = None
    
    def generate_usernames(self):
        try:
            count_str = self.count_entry.get().strip()
            length_str = self.length_entry.get().strip()
            valid_count, count_error = InputValidator.validate_number(count_str, 1, 10000)
            if not valid_count:
                Toast.show(self.root, f"Invalid count: {count_error}", "error")
                return
            
            valid_length, length_error = InputValidator.validate_number(length_str, 1, 39)
            if not valid_length:
                Toast.show(self.root, f"Invalid length: {length_error}", "error")
                return
            
            count = int(count_str)
            length = int(length_str)
            settings.set("generation_profile", self._get_generation_profile())

            platforms, error = self._resolve_generation_platforms()
            if error:
                Toast.show(self.root, error, "warning")
                return

            platform_rules = [self._get_platform_generation_rules(p) for p in platforms]
            min_required = max(r["min_length"] for r in platform_rules)
            max_allowed = min(r["max_length"] for r in platform_rules)

            if min_required > max_allowed:
                Toast.show(self.root, "Generation rules conflict between platforms. Pick a single profile.", "error")
                return
            if length < min_required or length > max_allowed:
                Toast.show(
                    self.root,
                    f"Length must be between {min_required} and {max_allowed} for profile: {', '.join(platforms)}",
                    "warning"
                )
                return

            chars = set(platform_rules[0]["chars"])
            for rule in platform_rules[1:]:
                chars &= set(rule["chars"])

            if not chars:
                Toast.show(self.root, "No valid character set for selected generation profile.", "error")
                return

            char_list = sorted(chars)
            self.targets = []
            seen = set()
            attempts = 0
            max_attempts = max(count * 3000, 150000)

            while len(self.targets) < count and attempts < max_attempts:
                attempts += 1
                username = "".join(random.choice(char_list) for _ in range(length))
                if username in seen:
                    continue
                if not all(self._is_valid_for_generation_platform(p, username) for p in platforms):
                    continue
                seen.add(username)
                self.targets.append(username)

            search_space = len(char_list) ** length
            if len(self.targets) < count and search_space <= 2_000_000:
                start_idx = random.randint(0, max(0, search_space - 1))
                checked = 0
                idx = start_idx
                while len(self.targets) < count and checked < search_space:
                    username = self._index_to_username(idx, char_list, length)
                    if username not in seen and all(self._is_valid_for_generation_platform(p, username) for p in platforms):
                        seen.add(username)
                        self.targets.append(username)
                    checked += 1
                    idx += 1
                    if idx >= search_space:
                        idx = 0

            if not self.targets:
                Toast.show(self.root, "Could not generate usernames with these rules. Try a different length/profile.", "error")
                return

            self._save_generated_usernames_file(platforms)

            if len(self.targets) < count:
                self._log_to_console(
                    f"Generated {len(self.targets)}/{count} usernames (strict rules limited results)",
                    "warning"
                )
                Toast.show(self.root, f"Generated {len(self.targets)}/{count} due to strict rules", "warning")
            else:
                self._log_to_console(
                    f"Generated {len(self.targets)} usernames using profile: {', '.join(platforms)}",
                    "success"
                )
                Toast.show(self.root, f"Generated {len(self.targets)} usernames", "success")
            
        except Exception as e:
            Toast.show(self.root, f"Error generating usernames: {str(e)}", "error")
    
    def import_usernames(self):
        file_path = filedialog.askopenfilename(
            title="Select username file",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                raw = [line.strip().lower() for line in f if line.strip()]
            usernames = list(dict.fromkeys(raw))
            self.targets = usernames
            self._log_to_console(f"Imported {len(usernames)} usernames from file", "success")
            Toast.show(self.root, f"Imported {len(usernames)} unique usernames", "success")
            
        except Exception as e:
            Toast.show(self.root, f"Error importing file: {str(e)}", "error")
    
    def start_bulk(self):
        self.targets = list(dict.fromkeys([(u or "").strip().lower() for u in self.targets if (u or "").strip()]))
        if not self.targets:
            Toast.show(self.root, "No usernames to check! Generate or import first.", "warning")
            return
        if self.instagram_session_cookie:
            try:
                checker = self.engine.checkers.get("instagram")
                if checker and checker.validate_session_cookie():
                    self.instagram_session_valid_var.set("Session cookie: valid")
                else:
                    self.instagram_session_valid_var.set("Session cookie: invalid or expired")
            except Exception:
                self.instagram_session_valid_var.set("Session cookie: validation failed")
        self.current_bulk_stopped = False
        self.save_config()
        self.stat_total.set(0)
        self.stat_avail.set(0)
        self.results_cache.clear()
        self.platform_counters = {
            "instagram": {"available": 0, "possibly_available": 0, "taken": 0, "unknown": 0, "rate_limit": 0},
            "github": {"available": 0, "possibly_available": 0, "taken": 0, "unknown": 0, "rate_limit": 0},
            "pinterest": {"available": 0, "possibly_available": 0, "taken": 0, "unknown": 0, "rate_limit": 0}
        }
        self.platform_stats_var.set("IG A:0 P:0 T:0 U:0 | GH A:0 P:0 T:0 U:0 | PIN A:0 P:0 T:0 U:0")
        self.start_time = datetime.now().timestamp()
        self.bulk_start_btn.config(state='disabled')
        self.status_label.config(text="Bulk check running...")
        self.progress_bar['value'] = 0
        self.progress_bar['maximum'] = len(self.targets)
        self.live_export_path = os.path.join(EXPORTS_DIR, f"session_{self.session_id}.csv")
        self.live_jsonl_path = os.path.join(EXPORTS_DIR, f"session_{self.session_id}.jsonl")
        try:
            os.makedirs(EXPORTS_DIR, exist_ok=True)
            with open(self.live_export_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "username", "status", "platforms"])
            open(self.live_jsonl_path, "w", encoding="utf-8").close()
        except Exception:
            self.logger.exception("live_export_init_failed")
        thread = threading.Thread(target=self.run_bulk_check, daemon=True)
        thread.start()

    def recheck_possibly_available(self):
        candidates = []
        for item in self.results_cache:
            poss = item.get("possibly_available", [])
            if poss:
                candidates.append((item.get("username") or "").strip().lower())
        candidates = list(dict.fromkeys([c for c in candidates if c]))
        if not candidates:
            Toast.show(self.root, "No possibly available usernames to recheck", "warning")
            return
        self.targets = candidates
        Toast.show(self.root, f"Loaded {len(candidates)} usernames for recheck", "info")
        self.start_bulk()
    
    def run_bulk_check(self):
        self.engine.start_bulk(self.targets, self.handle_check_result)
        if self.current_bulk_stopped:
            self.root.after(0, self.finish_stopped_check)
        else:
            self.root.after(0, self.finish_bulk_check)
    
    def handle_check_result(self, data: Dict[str, Any]):
        self.root.after(0, lambda: self._update_stats(data))
        username = data['username']
        timestamp = data['timestamp']
        available = data.get('available_on', [])
        possibly_available = data.get('possibly_available', [])
        rate_limit_token = next((val for val in available + possibly_available if str(val).startswith("RATE_LIMIT")), None)
        if rate_limit_token is not None:
            platform = "instagram"
            token = str(rate_limit_token)
            if ":" in token:
                platform = token.split(":", 1)[1].strip() or "instagram"
            self.root.after(0, lambda p=platform: self._show_rate_limit_popup(p))
            self.engine.stop()
            self.current_bulk_stopped = True
            self.root.after(0, lambda p=platform: self.status_label.config(text=f"Paused: {p.title()} rate limit detected"))
            return
        if available:
            platforms = ", ".join([p.upper() for p in available])
            message = f"[{timestamp}] {username:<15} | Available on: {platforms}"
            tag = "success"
            self.results_cache.append(data)
            db.save_check_result(
                username,
                data['checked_platforms'],
                available,
                self.session_id
            )
            self.root.after(0, lambda m=message, t=tag: self._log_to_console(m, t))
            self._append_live_result(username, timestamp, "available", available)
            if self.desktop_notifications.get():
                notification_manager.notify_username_available(username, available)
            if self.auto_export.get():
                self.quick_export_available()
        elif possibly_available:
            platforms = ", ".join([p.upper() for p in possibly_available])
            message = f"[{timestamp}] {username:<15} | Possibly available on: {platforms}"
            tag = "warning"
            self.results_cache.append(data)
            db.save_check_result(
                username,
                data['checked_platforms'],
                possibly_available,
                self.session_id
            )
            self.root.after(0, lambda m=message, t=tag: self._log_to_console(m, t))
            self._append_live_result(username, timestamp, "possibly_available", possibly_available)
        else:
            if not self.hide_taken.get():
                message = f"[{timestamp}] {username:<15} | Taken"
                self.root.after(0, lambda m=message: self._log_to_console(m, "fail"))
            db.save_check_result(
                username,
                data['checked_platforms'],
                [],
                self.session_id
            )
            self._append_live_result(username, timestamp, "taken", [])
    
    def _update_stats(self, data: Dict[str, Any]):
        new_total = self.stat_total.get() + 1
        self.stat_total.set(new_total)

        available_values = [v for v in data.get('available_on', []) if not str(v).startswith("RATE_LIMIT")]
        if available_values:
            new_avail = self.stat_avail.get() + 1
            self.stat_avail.set(new_avail)
        
        if new_total % 5 == 0:
            if new_total > 0:
                rate = (self.stat_avail.get() / new_total) * 100
                self.stat_rate.set(f"{rate:.1f}%")
            
            self.progress_bar['value'] = new_total
            
            if len(self.targets) > 0:
                percent = (new_total / len(self.targets)) * 100
                self.progress_percent.config(text=f"{percent:.0f}%")
                self.progress_label.config(text=f"Checking... {new_total}/{len(self.targets)}")
            
            if self.start_time:
                elapsed = datetime.now().timestamp() - self.start_time
                if elapsed > 0:
                    speed = new_total / elapsed
                    self.stat_speed.set(f"{speed:.1f}/s")
            
            try:
                db.update_session_stats(self.session_id, new_total, self.stat_avail.get())
            except Exception:
                pass
        else:
            if new_total % 1 == 0:
                self.progress_bar['value'] = new_total
        self._update_platform_counters(data)

    def _update_platform_counters(self, data: Dict[str, Any]):
        statuses = data.get("platform_status", {}) or {}
        for platform, status in statuses.items():
            if platform not in self.platform_counters:
                continue
            if status not in self.platform_counters[platform]:
                status = "unknown"
            self.platform_counters[platform][status] += 1
        ig = self.platform_counters["instagram"]
        gh = self.platform_counters["github"]
        pin = self.platform_counters["pinterest"]
        self.platform_stats_var.set(
            f"IG A:{ig['available']} P:{ig['possibly_available']} T:{ig['taken']} U:{ig['unknown']} | "
            f"GH A:{gh['available']} P:{gh['possibly_available']} T:{gh['taken']} U:{gh['unknown']} | "
            f"PIN A:{pin['available']} P:{pin['possibly_available']} T:{pin['taken']} U:{pin['unknown']}"
        )
    
    def finish_bulk_check(self):
        self.bulk_start_btn.config(state='normal')
        self.status_label.config(text="Check complete!")
        self.progress_label.config(text="Check complete!")
        self.progress_percent.config(text="100%")
        self._cleanup_generated_usernames_file()
        
        message = f"\nBulk check completed! Found {self.stat_avail.get()} available usernames out of {self.stat_total.get()} checked."
        self._log_to_console(message, "success")
        
        Toast.show(
            self.root,
            f"Found {self.stat_avail.get()} available usernames!",
            "success",
            5000
        )
        
        try:
            db.end_session(self.session_id)
        except Exception:
            pass
    
    def stop_audit(self):
        self.current_bulk_stopped = True
        self.engine.stop()
        self._cleanup_generated_usernames_file()
        self.bulk_start_btn.config(state='normal')
        if hasattr(self, 'monitor_btn'):
            self.monitor_btn.config(state='normal', text="Activate Monitor")
        self.status_label.config(text="Stopped")
        Toast.show(self.root, "Audit stopped", "info")
        self._log_to_console("Audit stopped by user", "warning")
    
    def start_monitor(self):
        target = self.monitor_target_entry.get().strip()
        
        if target == "username":
            target = ""
        
        if not target:
            Toast.show(self.root, "Please enter a username to monitor", "warning")
            return
        
        valid, error = InputValidator.validate_username(target)
        if not valid:
            Toast.show(self.root, f"Invalid username: {error}", "error")
            return
        try:
            interval = int(self.monitor_interval_entry.get())
            if interval < 5:
                Toast.show(self.root, "Interval must be at least 5 seconds", "warning")
                return
        except ValueError:
            Toast.show(self.root, "Invalid interval", "error")
            return
        self.save_config()
        self.monitor_btn.config(state='disabled', text="Monitoring...")
        self.status_label.config(text=f"Monitoring @{target}")
        thread = threading.Thread(
            target=lambda: self.engine.start_monitor(target, self.handle_monitor_result, interval),
            daemon=True
        )
        thread.start()
        
        self._log_to_monitor(f"Started monitoring @{target} (every {interval}s)", "info")
        Toast.show(self.root, f"Monitoring @{target}", "info")
    
    def handle_monitor_result(self, data: Dict[str, Any]):
        timestamp = data['timestamp']
        username = data['username']
        
        if data['available_on']:
            platforms = ", ".join([p.upper() for p in data['available_on']])
            message = f"[{timestamp}] @{username} is available on: {platforms}!"
            
            self.root.after(0, lambda m=message: self._log_to_monitor(m, "success"))
            
            if self.desktop_notifications.get():
                notification_manager.notify_username_available(username, data['available_on'])
            
            Toast.show(self.root, f"@{username} is available!", "success", 10000)
        else:
            message = f"[{timestamp}] Still taken..."
            self.root.after(0, lambda m=message: self._log_to_monitor(m, "fail"))
    
    def export_results(self):
        if not self.results_cache:
            Toast.show(self.root, "No results to export", "warning")
            return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[
                ("Text files", "*.txt"),
                ("CSV files", "*.csv"),
                ("JSON files", "*.json"),
                ("All files", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            ext = os.path.splitext(file_path)[1].lower()
            
            if ext == '.csv':
                self._export_csv(file_path)
            elif ext == '.json':
                self._export_json(file_path)
            else:
                self._export_txt(file_path)
            
            Toast.show(self.root, f"Exported {len(self.results_cache)} results", "success")
            self._log_to_console(f"Exported to {file_path}", "success")
            
        except Exception as e:
            Toast.show(self.root, f"Export failed: {str(e)}", "error")
    
    def _export_txt(self, file_path: str):
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("USERNAME CHECKER - AVAILABLE USERNAMES\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")
            
            for item in self.results_cache:
                platforms = ", ".join([p.upper() for p in item['available_on']])
                f.write(f"Username: @{item['username']}\n")
                f.write(f"Platforms: {platforms}\n")
                f.write(f"Timestamp: {item['timestamp']}\n")
                f.write("-" * 60 + "\n")
    
    def _export_csv(self, file_path: str):
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Username', 'Platforms', 'Timestamp'])
            
            for item in self.results_cache:
                platforms = ", ".join(item['available_on'])
                writer.writerow([item['username'], platforms, item['timestamp']])
    
    def _export_json(self, file_path: str):
        export_data = {
            'generated_at': datetime.now().isoformat(),
            'total_available': len(self.results_cache),
            'session_id': self.session_id,
            'results': self.results_cache
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2)
    
    def quick_export_available(self):
        try:
            os.makedirs(EXPORTS_DIR, exist_ok=True)
            filename = os.path.join(EXPORTS_DIR, f"available_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
            
            with open(filename, 'w', encoding='utf-8') as f:
                for item in self.results_cache:
                    platforms = ", ".join(item['available_on'])
                    f.write(f"{item['username']} | {platforms}\n")
        except Exception:
            pass
    
    def refresh_proxy_list(self):
        for item in self.proxy_tree.get_children():
            self.proxy_tree.delete(item)
        
        proxies = list(self.proxy_mgr.proxies)
        good_count = 0
        bad_count = 0
        
        batch_size = 50
        for i in range(0, len(proxies), batch_size):
            batch = proxies[i:i + batch_size]
            
            for proxy in batch:
                is_bad = self.proxy_mgr.is_blacklisted(proxy)
                status = "BAD" if is_bad else "OK"
                tag = 'bad' if is_bad else 'good'
                
                if is_bad:
                    bad_count += 1
                else:
                    good_count += 1
                
                self.proxy_tree.insert('', 'end', values=(proxy, status, "-"), tags=(tag,))
            
            if i + batch_size < len(proxies):
                self.root.update_idletasks()
        
        total = len(proxies)
        self.proxy_stats_label.config(
            text=f"Total: {total} | Good: {good_count} | Bad: {bad_count}"
        )
    
    def add_proxy(self):
        proxy_str = self.proxy_entry.get().strip()
        
        if "host:port" in proxy_str or not proxy_str:
            Toast.show(self.root, "Please enter a valid proxy", "warning")
            return
        valid, error = InputValidator.validate_proxy(proxy_str)
        if not valid:
            Toast.show(self.root, f"Invalid proxy: {error}", "error")
            return
        if self.proxy_mgr.add_proxy(proxy_str):
            self.proxy_entry.delete(0, tk.END)
            self.refresh_proxy_list()
            Toast.show(self.root, "Proxy added", "success")
        else:
            Toast.show(self.root, "Proxy already exists", "warning")
    
    def remove_proxy(self):
        selection = self.proxy_tree.selection()
        if not selection:
            Toast.show(self.root, "No proxy selected", "warning")
            return
        
        item = self.proxy_tree.item(selection[0])
        proxy = item['values'][0]
        
        if self.proxy_mgr.remove_proxy(proxy):
            self.refresh_proxy_list()
            Toast.show(self.root, "Proxy removed", "success")
    
    def check_proxies(self):
        proxies = list(self.proxy_mgr.proxies)
        
        if not proxies:
            Toast.show(self.root, "No proxies to check", "warning")
            return
        
        Toast.show(self.root, f"Checking {len(proxies)} proxies...", "info")
        
        def worker():
            results = check_proxies(proxies, workers=min(50, max(5, len(proxies))))
            ok = sum(1 for r in results if r[1])
            bad = len(results) - ok
            
            self.root.after(0, lambda: Toast.show(
                self.root,
                f"Check complete! OK: {ok} | Bad: {bad}",
                "success"
            ))
            
            self.proxy_mgr.load_blacklist()
            self.root.after(0, self.refresh_proxy_list)
        
        threading.Thread(target=worker, daemon=True).start()
    
    def remove_bad_proxies(self):
        bad = [p for p in self.proxy_mgr.proxies if self.proxy_mgr.is_blacklisted(p)]
        
        if not bad:
            Toast.show(self.root, "No bad proxies to remove", "info")
            return
        
        if not messagebox.askyesno("Confirm", f"Remove {len(bad)} bad proxies?"):
            return
        
        for proxy in bad:
            self.proxy_mgr.remove_proxy(proxy)
        
        self.refresh_proxy_list()
        Toast.show(self.root, f"Removed {len(bad)} bad proxies", "success")
    
    def export_proxies(self):
        try:
            good = [p for p in self.proxy_mgr.proxies if not self.proxy_mgr.is_blacklisted(p)]
            bad = [p for p in self.proxy_mgr.proxies if self.proxy_mgr.is_blacklisted(p)]
            
            os.makedirs(EXPORTS_DIR, exist_ok=True)
            
            with open(os.path.join(EXPORTS_DIR, 'good_proxies.txt'), 'w') as f:
                f.write('\n'.join(good))
            
            with open(os.path.join(EXPORTS_DIR, 'bad_proxies.txt'), 'w') as f:
                f.write('\n'.join(bad))
            
            Toast.show(self.root, f"Exported {len(good)} good and {len(bad)} bad proxies", "success")
        except Exception as e:
            Toast.show(self.root, f"Export failed: {str(e)}", "error")
    
    def save_config(self):
        updates = {f"platforms.{platform}": var.get() for platform, var in self.platform_vars.items()}
        updates["use_proxies"] = self.use_proxies.get()
        updates["mode"] = self.mode_var.get()
        if hasattr(self, "generation_profile_var"):
            updates["generation_profile"] = self._get_generation_profile()
        settings.set_many(updates)
        self.engine.refresh_settings()
    
    def save_settings(self):
        webhook = self.webhook_entry.get().strip() if hasattr(self, 'webhook_entry') else ""
        if webhook and webhook != "https://discord.com/api/webhooks/...":
            valid, error = InputValidator.validate_url(webhook)
            if not valid:
                Toast.show(self.root, f"Invalid webhook URL: {error}", "error")
                return
            webhook_value = webhook
        else:
            webhook_value = ""
        
        threads_str = self.threads_entry.get().strip() if hasattr(self, 'threads_entry') else "10"
        valid, error = InputValidator.validate_number(threads_str, 1, 100)
        if not valid:
            Toast.show(self.root, f"Invalid thread count: {error}", "error")
            return

        try:
            jitter_min = float(self.jitter_min_entry.get().strip()) if hasattr(self, "jitter_min_entry") else 0.5
            jitter_max = float(self.jitter_max_entry.get().strip()) if hasattr(self, "jitter_max_entry") else 1.5
        except Exception:
            Toast.show(self.root, "Invalid delay values. Use numbers like 0.5 and 1.5", "error")
            return

        if jitter_min < 0 or jitter_max < 0:
            Toast.show(self.root, "Delay values cannot be negative", "error")
            return
        if jitter_max < jitter_min:
            Toast.show(self.root, "Delay max must be greater than or equal to min", "error")
            return

        updates = {
            "webhook_url": webhook_value,
            "threads": int(threads_str),
            "theme": self.theme_manager.get_current_theme(),
            "mode": self.mode_var.get(),
            "instagram_threads": 2 if self.mode_var.get() == "safe" else 4,
            "jitter_min": jitter_min,
            "jitter_max": jitter_max
        }

        if hasattr(self, "gh_min_entry") and hasattr(self, "gh_max_entry"):
            gh_min_str = self.gh_min_entry.get().strip()
            gh_max_str = self.gh_max_entry.get().strip()
            valid_min, err_min = InputValidator.validate_number(gh_min_str, 1, 39)
            valid_max, err_max = InputValidator.validate_number(gh_max_str, 1, 39)
            if not valid_min:
                Toast.show(self.root, f"Invalid GitHub min length: {err_min}", "error")
                return
            if not valid_max:
                Toast.show(self.root, f"Invalid GitHub max length: {err_max}", "error")
                return
            gh_min = int(gh_min_str)
            gh_max = int(gh_max_str)
            if gh_max < gh_min:
                Toast.show(self.root, "GitHub max length must be >= min length", "error")
                return

            updates.update({
                "username_rules.github.min_length": gh_min,
                "username_rules.github.max_length": gh_max,
                "username_rules.github.allow_hyphen": self.gh_allow_hyphen_var.get(),
                "username_rules.github.allow_underscore": self.gh_allow_underscore_var.get(),
                "username_rules.github.allow_dot": self.gh_allow_dot_var.get(),
                "username_rules.github.forbid_leading_hyphen": self.gh_forbid_leading_hyphen_var.get(),
                "username_rules.github.forbid_trailing_hyphen": self.gh_forbid_trailing_hyphen_var.get(),
                "username_rules.github.forbid_double_hyphen": self.gh_forbid_double_hyphen_var.get()
            })

        if hasattr(self, "pin_min_entry") and hasattr(self, "pin_max_entry"):
            pin_min_str = self.pin_min_entry.get().strip()
            pin_max_str = self.pin_max_entry.get().strip()
            valid_min, err_min = InputValidator.validate_number(pin_min_str, 1, 30)
            valid_max, err_max = InputValidator.validate_number(pin_max_str, 1, 30)
            if not valid_min:
                Toast.show(self.root, f"Invalid Pinterest min length: {err_min}", "error")
                return
            if not valid_max:
                Toast.show(self.root, f"Invalid Pinterest max length: {err_max}", "error")
                return
            pin_min = int(pin_min_str)
            pin_max = int(pin_max_str)
            if pin_max < pin_min:
                Toast.show(self.root, "Pinterest max length must be >= min length", "error")
                return

            updates.update({
                "username_rules.pinterest.min_length": pin_min,
                "username_rules.pinterest.max_length": pin_max,
                "username_rules.pinterest.allow_hyphen": self.pin_allow_hyphen_var.get(),
                "username_rules.pinterest.allow_underscore": self.pin_allow_underscore_var.get(),
                "username_rules.pinterest.allow_dot": self.pin_allow_dot_var.get(),
                "username_rules.pinterest.forbid_numeric_only": self.pin_forbid_numeric_only_var.get()
            })

        if hasattr(self, "ig_min_entry") and hasattr(self, "ig_max_entry"):
            ig_min_str = self.ig_min_entry.get().strip()
            ig_max_str = self.ig_max_entry.get().strip()
            valid_min, err_min = InputValidator.validate_number(ig_min_str, 1, 30)
            valid_max, err_max = InputValidator.validate_number(ig_max_str, 1, 30)
            if not valid_min:
                Toast.show(self.root, f"Invalid Instagram min length: {err_min}", "error")
                return
            if not valid_max:
                Toast.show(self.root, f"Invalid Instagram max length: {err_max}", "error")
                return
            ig_min = int(ig_min_str)
            ig_max = int(ig_max_str)
            if ig_max < ig_min:
                Toast.show(self.root, "Instagram max length must be >= min length", "error")
                return

            updates.update({
                "username_rules.instagram.min_length": ig_min,
                "username_rules.instagram.max_length": ig_max,
                "username_rules.instagram.allow_underscore": self.ig_allow_underscore_var.get(),
                "username_rules.instagram.allow_dot": self.ig_allow_dot_var.get(),
                "username_rules.instagram.forbid_numeric_only": self.ig_forbid_numeric_only_var.get(),
                "username_rules.instagram.forbid_leading_dot": self.ig_forbid_leading_dot_var.get(),
                "username_rules.instagram.forbid_trailing_dot": self.ig_forbid_trailing_dot_var.get(),
                "username_rules.instagram.forbid_consecutive_dots": self.ig_forbid_consecutive_dots_var.get()
            })

        settings.set_many(updates)
        self.engine.refresh_settings()
        Toast.show(self.root, "Settings saved successfully!", "success")

    def test_webhook(self):
        webhook = self.webhook_entry.get().strip() if hasattr(self, 'webhook_entry') else ""
        if not webhook or webhook == "https://discord.com/api/webhooks/...":
            Toast.show(self.root, "Please enter a webhook URL", "warning")
            return
        valid, error = InputValidator.validate_url(webhook)
        if not valid:
            Toast.show(self.root, f"Invalid webhook URL: {error}", "error")
            return
        try:
            import requests
            payload = {
                "username": "Username Checker",
                "content": "Webhook test: your configuration is working."
            }
            response = requests.post(webhook, json=payload, timeout=8)
            if response.status_code >= 400:
                Toast.show(self.root, f"Webhook test failed ({response.status_code})", "error")
                return
            settings.set_many({"webhook_url": webhook})
            Toast.show(self.root, "Webhook test sent successfully!", "success")
        except Exception as exc:
            Toast.show(self.root, f"Webhook test failed: {exc}", "error")
    
    def change_theme(self, event=None):
        if hasattr(self, '_theme_changing') and self._theme_changing:
            return
        
        theme_key = self.theme_var.get()
        
        if theme_key == self.theme_manager.get_current_theme():
            return
        
        self._theme_changing = True
        
        if self.theme_manager.apply_theme(theme_key):
            Toast.show(self.root, f"Theme changed!", "success")
        
        self._theme_changing = False
    
    def toggle_theme_mode(self):
        if hasattr(self, '_theme_changing') and self._theme_changing:
            return
        
        self._theme_changing = True
        
        self.theme_manager.toggle_mode()
        self.theme_var.set(self.theme_manager.get_current_theme())
        
        self._theme_changing = False
    
    def _update_instagram_cookie(self):
        self.instagram_session_cookie = self.instagram_cookie_entry.get()
        from core.platforms import set_instagram_session_cookie
        set_instagram_session_cookie(self.instagram_session_cookie)
        self.instagram_session_valid_var.set("Session cookie: not checked")
        Toast.show(self.root, "Instagram session cookie updated", "success")

    def _validate_instagram_session(self):
        try:
            checker = self.engine.checkers.get("instagram")
            if checker and checker.validate_session_cookie():
                self.instagram_session_valid_var.set("Session cookie: valid")
                Toast.show(self.root, "Instagram session is valid", "success")
            else:
                self.instagram_session_valid_var.set("Session cookie: invalid or expired")
                Toast.show(self.root, "Instagram session is invalid", "warning")
        except Exception:
            self.instagram_session_valid_var.set("Session cookie: validation failed")
            Toast.show(self.root, "Session validation failed", "error")
    
    def get_enabled_platforms(self) -> List[str]:
        return [p for p, var in self.platform_vars.items() if var.get()]
    
    def auto_save(self):
        if self.results_cache and self.auto_export.get():
            self.quick_export_available()
        self.root.after(60000, self.auto_save)

    def finish_stopped_check(self):
        self.bulk_start_btn.config(state='normal')
        self.status_label.config(text="Stopped")
        self.progress_label.config(text="Stopped by user")
        self._cleanup_generated_usernames_file()
        total = self.stat_total.get()
        if len(self.targets) > 0:
            percent = (total / len(self.targets)) * 100
            self.progress_percent.config(text=f"{percent:.0f}%")
        self._log_to_console("Bulk check stopped", "warning")

    def _append_live_result(self, username: str, timestamp: str, status: str, platforms: List[str]):
        if not self.live_export_path:
            return
        try:
            with open(self.live_export_path, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([timestamp, username, status, ",".join(platforms)])
            if self.live_jsonl_path:
                with open(self.live_jsonl_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps({
                        "timestamp": timestamp,
                        "username": username,
                        "status": status,
                        "platforms": platforms,
                        "session_id": self.session_id
                    }, ensure_ascii=False) + "\n")
        except Exception:
            self.logger.exception("live_export_append_failed")

    def _recover_last_session_file(self):
        try:
            if not os.path.exists(EXPORTS_DIR):
                return
            files = [os.path.join(EXPORTS_DIR, f) for f in os.listdir(EXPORTS_DIR) if f.startswith("session_") and f.endswith(".jsonl")]
            if not files:
                return
            last_file = max(files, key=os.path.getmtime)
            count = 0
            with open(last_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        count += 1
            if count > 0:
                self._log_to_console(f"Recovered previous session log: {os.path.basename(last_file)} ({count} lines)", "info")
        except Exception:
            self.logger.exception("session_recovery_failed")

    def _log_startup_health(self):
        try:
            stats = db.get_statistics(1)
            proxies = len(self.proxy_mgr.proxies)
            self._log_to_console(f"Health | DB OK | checks_24h={stats['total_checks']} | proxies={proxies}", "info")
        except Exception:
            self.logger.exception("startup_health_log_failed")

    def _show_rate_limit_popup(self, platform: str):
        try:
            if self.rate_limit_popup and self.rate_limit_popup.winfo_exists():
                self.rate_limit_popup.destroy()
        except Exception:
            pass

        popup = tk.Toplevel(self.root)
        popup.title("Rate Limit Detected")
        popup.geometry("460x230")
        popup.resizable(False, False)
        popup.transient(self.root)
        popup.attributes("-topmost", True)
        frame = ttk.Frame(popup, padding=16)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame,
            text=f"Rate limit detected on {platform.title()}",
            font=("Segoe UI", 12, "bold")
        ).pack(anchor="w", pady=(0, 10))

        message = (
            "Recommendations:\n"
            "1. Enable and rotate proxies.\n"
            "2. Increase Instagram delay (jitter).\n"
            "3. Reduce thread count.\n"
            "4. Wait a few minutes before retrying."
        )
        ttk.Label(
            frame,
            text=message,
            justify=tk.LEFT,
            font=("Segoe UI", 10)
        ).pack(anchor="w")

        ttk.Button(
            frame,
            text="OK",
            command=popup.destroy
        ).pack(anchor="e", pady=(16, 0))

        self.rate_limit_popup = popup
        self._log_to_console(f"Rate limit detected on {platform.upper()}", "warning")
    
    def refresh_ui(self):
        self.refresh_proxy_list()
        Toast.show(self.root, "UI refreshed", "info")
    
    def _log_to_console(self, message: str, tag: str = "info"):
        self.console.config(state="normal")
        self.console.insert("end", f"{message}\n", tag)
        
        lines = int(self.console.index('end-1c').split('.')[0])
        if lines > 1000:
            self.console.delete("1.0", "100.0")
        
        if random.random() < 0.1 or "success" in tag or "error" in tag:
            self.console.see("end")
        
        self.console.config(state="disabled")
    
    def _log_to_monitor(self, message: str, tag: str = "info"):
        self.monitor_console.config(state="normal")
        self.monitor_console.insert("end", f"{message}\n", tag)
        
        lines = int(self.monitor_console.index('end-1c').split('.')[0])
        if lines > 500:
            self.monitor_console.delete("1.0", "50.0")
        
        self.monitor_console.see("end")
        self.monitor_console.config(state="disabled")
    
    def on_closing(self):
        if self.engine.active:
            if not messagebox.askyesno("Confirm Exit", "An audit is running. Are you sure you want to quit?"):
                return
        self.engine.close()
        self._cleanup_generated_usernames_file()
        try:
            db.close()
        except Exception:
            pass
        self.root.destroy()
    
    def run(self):
        
        self.root.deiconify()
        self.root.update_idletasks()
        self._apply_dark_titlebar()
        self.root.after(80, self._apply_dark_titlebar)
        self.root.after(300, self._apply_dark_titlebar)
        self.root.after(900, self._apply_dark_titlebar)
        
        self.root.mainloop()

    def _apply_dark_titlebar(self):
        try:
            ws = self.root.tk.call("tk", "windowingsystem")
        except Exception:
            ws = "win32"
        if ws == "win32":
            try:
                import ctypes
                hwnd = ctypes.c_void_p(self.root.winfo_id())
                use_dark = ctypes.c_int(1)
                for attr in (20, 19):
                    try:
                        ctypes.windll.dwmapi.DwmSetWindowAttribute(
                            hwnd,
                            ctypes.c_uint(attr),
                            ctypes.byref(use_dark),
                            ctypes.sizeof(use_dark)
                        )
                    except Exception:
                        pass
                caption_color = ctypes.c_int(0x001c1c1c)
                text_color = ctypes.c_int(0x00FFFFFF)
                for attr, value in ((35, caption_color), (36, text_color)):
                    try:
                        ctypes.windll.dwmapi.DwmSetWindowAttribute(
                            hwnd,
                            ctypes.c_uint(attr),
                            ctypes.byref(value),
                            ctypes.sizeof(value)
                        )
                    except Exception:
                        pass
                try:
                    import pywinstyles
                    pywinstyles.change_header_color(self.root, "#1c1c1c")
                except Exception:
                    pass
                try:
                    SWP_NOMOVE = 0x0002
                    SWP_NOSIZE = 0x0001
                    SWP_NOZORDER = 0x0004
                    SWP_FRAMECHANGED = 0x0020
                    ctypes.windll.user32.SetWindowPos(
                        hwnd,
                        None,
                        0,
                        0,
                        0,
                        0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED
                    )
                except Exception:
                    pass
            except Exception:
                pass
            return
        if ws == "aqua":
            try:
                self.root.tk.call("::tk::unsupported::MacWindowStyle", "appearance", self.root._w, "darkaqua")
            except Exception:
                try:
                    self.root.tk.call("::tk::unsupported::MacWindowStyle", "appearance", self.root._w, "dark")
                except Exception:
                    pass
            return
        if ws == "x11":
            try:
                self.root.tk.call("option", "add", "*background", "#1c1c1c")
            except Exception:
                pass
            return


MainWindow = AppWindow
