import asyncio
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, font
from datetime import datetime, timedelta
import threading
import os
import json
import hashlib
import base64
from playwright.async_api import async_playwright

# ======================= ACTIVATION KEY =======================
ACTIVATION_KEY = "PRANAV2024"   # Change this to your desired key
# ==============================================================

# ======================= LICENSE MANAGER =======================
class LicenseManager:
    """Handles secure 7-day activation with local storage and anti-tampering."""

    APP_NAME = "WhatsAppGroupMessenger"
    LICENSE_FILE = "license.dat"
    SALT = "WAGM_SALT_2024_SECURE"  # Used for signature

    @staticmethod
    def get_license_path():
        """Return the full path to the license file (stored in AppData)."""
        if os.name == 'nt':  # Windows
            base = os.getenv('APPDATA')
        else:
            base = os.path.expanduser('~/.config')
        folder = os.path.join(base, LicenseManager.APP_NAME)
        os.makedirs(folder, exist_ok=True)
        return os.path.join(folder, LicenseManager.LICENSE_FILE)

    @staticmethod
    def _generate_signature(data):
        """Create a SHA-256 signature of the data combined with a secret salt."""
        combined = data + LicenseManager.SALT
        return hashlib.sha256(combined.encode('utf-8')).hexdigest()

    @staticmethod
    def save_license(activation_key, activation_date=None):
        """Store the activation key and date with a signature."""
        if activation_date is None:
            activation_date = datetime.now().isoformat()
        data = {
            "key": activation_key,
            "date": activation_date,
        }
        # Create a signature over the data (excluding signature itself)
        data_str = json.dumps(data, sort_keys=True)
        signature = LicenseManager._generate_signature(data_str)
        license_data = {
            "data": data,
            "signature": signature
        }
        path = LicenseManager.get_license_path()
        with open(path, 'w') as f:
            json.dump(license_data, f)
        return True

    @staticmethod
    def check_license():
        """
        Check if a valid, non-expired license exists.
        Returns: (is_valid, days_left, activation_date, expiry_date, key)
        """
        path = LicenseManager.get_license_path()
        if not os.path.exists(path):
            return False, 0, None, None, None

        try:
            with open(path, 'r') as f:
                license_data = json.load(f)
        except (json.JSONDecodeError, IOError):
            # Corrupted file -> treat as invalid
            return False, 0, None, None, None

        # Verify structure
        if "data" not in license_data or "signature" not in license_data:
            return False, 0, None, None, None

        data = license_data["data"]
        signature = license_data["signature"]

        # Verify signature
        data_str = json.dumps(data, sort_keys=True)
        expected_sig = LicenseManager._generate_signature(data_str)
        if signature != expected_sig:
            # Tampered -> invalid
            return False, 0, None, None, None

        # Check key matches the hardcoded key (optional)
        if data.get("key") != ACTIVATION_KEY:
            return False, 0, None, None, None

        # Parse activation date
        try:
            activation_date = datetime.fromisoformat(data["date"])
        except (ValueError, KeyError):
            return False, 0, None, None, None

        # Calculate expiry (7 days from activation)
        expiry_date = activation_date + timedelta(days=7)
        now = datetime.now()

        if now > expiry_date:
            # Expired
            days_left = 0
            return False, days_left, activation_date, expiry_date, data.get("key")
        else:
            days_left = (expiry_date - now).days
            return True, days_left, activation_date, expiry_date, data.get("key")

    @staticmethod
    def days_remaining():
        """Return the number of days remaining until expiry (or 0 if expired/invalid)."""
        valid, days, _, _, _ = LicenseManager.check_license()
        return days if valid else 0

    @staticmethod
    def license_expired():
        """Return True if license is expired or invalid."""
        valid, _, _, _, _ = LicenseManager.check_license()
        return not valid

    @staticmethod
    def show_activation_dialog(parent):
        """Show a dialog that forces re-activation (used when expired)."""
        # This is a utility; we already have LoginWindow for this purpose.
        # We'll keep it as a placeholder for potential future use.
        pass

# ======================= THEME ENGINE ==========================
class ThemeManager:
    """Centralised theme management with dark/light support."""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.current_theme = "light"  # "light" or "dark"
        self.style = ttk.Style()
        self.style.theme_use("clam")

        # Define colour palettes
        self.light = {
            "bg": "#F8FAFC",
            "fg": "#0F172A",
            "card_bg": "#FFFFFF",
            "card_fg": "#0F172A",
            "card_shadow": "#CBD5E1",
            "input_bg": "#FFFFFF",
            "input_fg": "#0F172A",
            "input_border": "#E2E8F0",
            "primary": "#6366F1",
            "secondary": "#8B5CF6",
            "accent": "#06B6D4",
            "success": "#10B981",
            "warning": "#F59E0B",
            "danger": "#EF4444",
            "text_secondary": "#64748B",
            "log_bg": "#F1F5F9",
            "log_fg": "#0F172A",
            "separator": "#E2E8F0",
            "hover_primary": "#4F46E5",
        }

        self.dark = {
            "bg": "#0F172A",
            "fg": "#F1F5F9",
            "card_bg": "#1E293B",
            "card_fg": "#F1F5F9",
            "card_shadow": "#0F172A",
            "input_bg": "#334155",
            "input_fg": "#F1F5F9",
            "input_border": "#475569",
            "primary": "#818CF8",
            "secondary": "#A78BFA",
            "accent": "#22D3EE",
            "success": "#34D399",
            "warning": "#FBBF24",
            "danger": "#F87171",
            "text_secondary": "#94A3B8",
            "log_bg": "#1E293B",
            "log_fg": "#F1F5F9",
            "separator": "#334155",
            "hover_primary": "#6366F1",
        }

        self._apply_theme("light")

    def toggle_theme(self):
        """Switch between light and dark."""
        new_theme = "dark" if self.current_theme == "light" else "light"
        self._apply_theme(new_theme)
        self.current_theme = new_theme

    def _apply_theme(self, theme_name):
        palette = self.light if theme_name == "light" else self.dark
        self.palette = palette

        # Configure ttk styles
        self.style.configure("TFrame", background=palette["bg"])
        self.style.configure("TLabel", background=palette["bg"], foreground=palette["fg"])
        self.style.configure("TButton", background=palette["primary"], foreground="white",
                             borderwidth=0, focusthickness=0, padding=8)
        self.style.map("TButton",
                       background=[("active", palette["hover_primary"]),
                                   ("disabled", palette["text_secondary"])])
        self.style.configure("Card.TFrame", background=palette["card_bg"], relief="flat", borderwidth=0)
        self.style.configure("Title.TLabel", font=("Segoe UI", 14, "bold"), background=palette["bg"],
                             foreground=palette["fg"])
        self.style.configure("Subtitle.TLabel", font=("Segoe UI", 10), background=palette["bg"],
                             foreground=palette["text_secondary"])
        self.style.configure("Log.TFrame", background=palette["log_bg"])
        self.style.configure("Log.TLabel", background=palette["log_bg"], foreground=palette["log_fg"])
        self.style.configure("Accent.TButton", background=palette["accent"], foreground="white")
        self.style.map("Accent.TButton", background=[("active", "#0891B2")])
        self.style.configure("Success.TButton", background=palette["success"], foreground="white")
        self.style.map("Success.TButton", background=[("active", "#059669")])
        self.style.configure("Danger.TButton", background=palette["danger"], foreground="white")
        self.style.map("Danger.TButton", background=[("active", "#DC2626")])

# ======================= CUSTOM WIDGETS ========================
class GradientButton(tk.Canvas):
    """A custom button with a gradient background and hover effects."""
    def __init__(self, master, text, command=None, width=120, height=40,
                 color1="#6366F1", color2="#8B5CF6", text_color="white",
                 font=("Segoe UI", 10, "bold"), corner_radius=10):
        super().__init__(master, width=width, height=height, highlightthickness=0, bd=0)
        self.command = command
        self.color1 = color1
        self.color2 = color2
        self.text = text
        self.text_color = text_color
        self.font = font
        self.corner_radius = corner_radius
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)
        self.draw_button(color1, color2)

    def draw_button(self, c1, c2):
        self.delete("all")
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        r = self.corner_radius
        self.create_round_rect(0, 0, w, h, r, fill=c1, outline="")
        self.create_text(w//2, h//2, text=self.text, fill=self.text_color,
                         font=self.font, anchor="center")

    def create_round_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = (x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2,
                  x2-r, y2, x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1)
        self.create_polygon(points, smooth=True, **kwargs)

    def on_enter(self, e):
        self.draw_button(self.color2, self.color1)

    def on_leave(self, e):
        self.draw_button(self.color1, self.color2)

    def on_click(self, e):
        if self.command:
            self.command()

# ======================= LOGIN WINDOW ===========================
class LoginWindow:
    """Modern login window for activation key verification."""
    def __init__(self, master, on_success):
        self.master = master
        self.on_success = on_success
        self.master.title("WhatsApp Group Messenger – Login")
        self.master.geometry("420x380")
        self.master.resizable(False, False)
        self.master.configure(bg="#F8FAFC")

        # Center window
        self.master.eval('tk::PlaceWindow . center')

        # Main card
        card = ttk.Frame(self.master, style="Card.TFrame")
        card.pack(fill=tk.BOTH, expand=True, padx=30, pady=30)

        # Logo / icon
        icon = tk.Label(card, text="💬", font=("Segoe UI", 48), bg="white", fg="#6366F1")
        icon.pack(pady=(20, 5))

        title = tk.Label(card, text="WhatsApp Group Messenger", font=("Segoe UI", 18, "bold"),
                         bg="white", fg="#0F172A")
        title.pack()

        subtitle = tk.Label(card, text="Enter your activation key to continue",
                            font=("Segoe UI", 10), bg="white", fg="#64748B")
        subtitle.pack(pady=(0, 20))

        # Show expiry info if license exists but expired
        valid, days, act_date, exp_date, key = LicenseManager.check_license()
        if not valid and act_date is not None:
            expiry_msg = f"Your license expired on {exp_date.strftime('%Y-%m-%d')}. Please enter a valid key to reactivate."
            expire_label = tk.Label(card, text=expiry_msg, font=("Segoe UI", 9),
                                    bg="white", fg="#EF4444", wraplength=300)
            expire_label.pack(pady=(0, 10))

        # Key entry
        self.key_var = tk.StringVar()
        entry_frame = ttk.Frame(card)
        entry_frame.pack(pady=10, padx=20, fill=tk.X)
        entry = ttk.Entry(entry_frame, textvariable=self.key_var, show="•",
                          font=("Segoe UI", 12), width=30)
        entry.pack(fill=tk.X, expand=True)
        entry.bind('<Return>', lambda e: self.verify())

        # Verify button
        self.verify_btn = GradientButton(card, text="🔓 Unlock", command=self.verify,
                                         width=200, height=45, color1="#6366F1", color2="#8B5CF6")
        self.verify_btn.pack(pady=15)

        # Status label
        self.status_label = tk.Label(card, text="", font=("Segoe UI", 10),
                                     bg="white", fg="red")
        self.status_label.pack(pady=5)

        # Footer
        footer = tk.Label(card, text="Developed by Pranav", font=("Segoe UI", 8, "italic"),
                          bg="white", fg="#94A3B8")
        footer.pack(side=tk.BOTTOM, pady=15)

    def verify(self):
        key = self.key_var.get().strip()
        if key == ACTIVATION_KEY:
            # Save license with current date
            LicenseManager.save_license(key)
            self.status_label.config(text="✅ Correct! Loading...", fg="#10B981")
            self.master.after(500, self._proceed)
        else:
            self.status_label.config(text="❌ Invalid activation key. Try again.", fg="#EF4444")
            self.key_var.set("")

    def _proceed(self):
        self.master.destroy()
        self.on_success()

# ======================= MAIN APPLICATION =======================
class WhatsAppGroupSender:
    def __init__(self, root, license_info=None):
        self.root = root
        self.root.title("WhatsApp Group Messenger Pro")
        self.root.geometry("1100x750")
        self.root.minsize(950, 650)
        self.root.configure(bg="#F8FAFC")

        self.theme = ThemeManager()
        self.is_running = False
        self.shortcuts_enabled = True
        self.license_info = license_info or {}  # Contains days_left, activation_date, expiry_date

        # Statistics
        self.total_groups = 0
        self.sent_success = 0
        self.sent_failed = 0
        self.start_time = None

        self._build_ui()
        self._bind_shortcuts()
        self._update_license_display()

        # Pre-fill groups
        self.groups_text.insert("1.0", "Ex\nYx\nZx")

    def _build_ui(self):
        """Construct the entire modern UI."""
        # Main container with padding
        main = ttk.Frame(self.root, style="TFrame")
        main.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        # ----- TOP NAVIGATION BAR -----
        nav = ttk.Frame(main, style="TFrame")
        nav.pack(fill=tk.X, pady=(0, 16))

        # Left: Logo + title + version
        left_nav = ttk.Frame(nav, style="TFrame")
        left_nav.pack(side=tk.LEFT, fill=tk.X, expand=True)

        logo = tk.Label(left_nav, text="💬", font=("Segoe UI", 20), bg=self.theme.palette["bg"])
        logo.pack(side=tk.LEFT, padx=(0, 8))

        title = tk.Label(left_nav, text="WhatsApp Group Messenger", font=("Segoe UI", 16, "bold"),
                         bg=self.theme.palette["bg"], fg=self.theme.palette["fg"])
        title.pack(side=tk.LEFT)

        version = tk.Label(left_nav, text="v3.0", font=("Segoe UI", 9),
                           bg=self.theme.palette["bg"], fg=self.theme.palette["text_secondary"])
        version.pack(side=tk.LEFT, padx=(8, 0))

        # Right: Theme toggle + user badge + license status
        right_nav = ttk.Frame(nav, style="TFrame")
        right_nav.pack(side=tk.RIGHT)

        # License status indicator (small badge)
        self.license_badge = tk.Label(right_nav, text="✅ Active", font=("Segoe UI", 9, "bold"),
                                      bg=self.theme.palette["success"], fg="white",
                                      padx=8, pady=2, relief="flat")
        self.license_badge.pack(side=tk.LEFT, padx=5)

        self.theme_btn = tk.Button(right_nav, text="🌙", font=("Segoe UI", 12),
                                   bg=self.theme.palette["bg"], fg=self.theme.palette["fg"],
                                   relief="flat", cursor="hand2", command=self._toggle_theme)
        self.theme_btn.pack(side=tk.LEFT, padx=5)

        user_badge = tk.Label(right_nav, text="👤 Pranav", font=("Segoe UI", 10),
                              bg=self.theme.palette["primary"], fg="white",
                              padx=10, pady=4, relief="flat")
        user_badge.pack(side=tk.LEFT, padx=5)

        # ----- DASHBOARD CARDS (Row 1) -----
        dash_frame = ttk.Frame(main, style="TFrame")
        dash_frame.pack(fill=tk.X, pady=(0, 16))

        # Card helper
        def create_card(parent, title, value, color, icon):
            card = ttk.Frame(parent, style="Card.TFrame")
            card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=4)
            inner = ttk.Frame(card, style="Card.TFrame")
            inner.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

            icon_label = tk.Label(inner, text=icon, font=("Segoe UI", 16), bg=self.theme.palette["card_bg"],
                                  fg=color)
            icon_label.pack(anchor=tk.W)

            value_label = tk.Label(inner, text=value, font=("Segoe UI", 22, "bold"),
                                   bg=self.theme.palette["card_bg"], fg=self.theme.palette["card_fg"])
            value_label.pack(anchor=tk.W, pady=(4, 0))

            title_label = tk.Label(inner, text=title, font=("Segoe UI", 9),
                                   bg=self.theme.palette["card_bg"], fg=self.theme.palette["text_secondary"])
            title_label.pack(anchor=tk.W)

            setattr(self, f"dash_{title.lower().replace(' ', '_')}_value", value_label)
            return card

        # Card data
        cards = [
            ("Total Groups", "0", self.theme.palette["primary"], "👥"),
            ("Sent Successfully", "0", self.theme.palette["success"], "✅"),
            ("Failed", "0", self.theme.palette["danger"], "❌"),
            ("Current Status", "Ready", self.theme.palette["accent"], "📊"),
        ]
        for title, val, color, icon in cards:
            create_card(dash_frame, title, val, color, icon)

        # ----- LICENSE STATUS CARD (Row 2) -----
        license_card = ttk.Frame(main, style="Card.TFrame")
        license_card.pack(fill=tk.X, pady=(0, 16))

        license_inner = ttk.Frame(license_card, style="Card.TFrame")
        license_inner.pack(fill=tk.X, padx=16, pady=12)

        # Left: License title and status
        left_license = ttk.Frame(license_inner, style="TFrame")
        left_license.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(left_license, text="🔐 License Status", font=("Segoe UI", 12, "bold"),
                 bg=self.theme.palette["card_bg"], fg=self.theme.palette["card_fg"]).pack(anchor=tk.W)

        self.license_status_label = tk.Label(left_license, text="Active", font=("Segoe UI", 10),
                                             bg=self.theme.palette["card_bg"], fg=self.theme.palette["success"])
        self.license_status_label.pack(anchor=tk.W)

        # Right: Days remaining and expiry
        right_license = ttk.Frame(license_inner, style="TFrame")
        right_license.pack(side=tk.RIGHT)

        self.days_label = tk.Label(right_license, text="7 days remaining", font=("Segoe UI", 10),
                                   bg=self.theme.palette["card_bg"], fg=self.theme.palette["text_secondary"])
        self.days_label.pack(anchor=tk.E)

        self.expiry_label = tk.Label(right_license, text="Expires: 2025-01-01", font=("Segoe UI", 9),
                                     bg=self.theme.palette["card_bg"], fg=self.theme.palette["text_secondary"])
        self.expiry_label.pack(anchor=tk.E)

        # ----- MAIN GRID: Left (Group + Message) | Right (Progress + Logs) -----
        content = ttk.Frame(main, style="TFrame")
        content.pack(fill=tk.BOTH, expand=True)

        # Left column
        left_col = ttk.Frame(content, style="TFrame")
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        # Group Management Section
        group_card = ttk.Frame(left_col, style="Card.TFrame")
        group_card.pack(fill=tk.X, pady=(0, 12))

        group_inner = ttk.Frame(group_card, style="Card.TFrame")
        group_inner.pack(fill=tk.X, padx=16, pady=16)

        group_header = ttk.Frame(group_inner, style="TFrame")
        group_header.pack(fill=tk.X, pady=(0, 8))
        tk.Label(group_header, text="👥 Group Management", font=("Segoe UI", 14, "bold"),
                 bg=self.theme.palette["card_bg"], fg=self.theme.palette["card_fg"]).pack(side=tk.LEFT)
        self.group_count_badge = tk.Label(group_header, text="0 groups", font=("Segoe UI", 9),
                                          bg=self.theme.palette["primary"], fg="white",
                                          padx=8, pady=2, relief="flat")
        self.group_count_badge.pack(side=tk.RIGHT)

        self.groups_text = scrolledtext.ScrolledText(
            group_inner, height=6, font=("Consolas", 10),
            bg=self.theme.palette["input_bg"], fg=self.theme.palette["input_fg"],
            insertbackground=self.theme.palette["fg"],
            relief="flat", borderwidth=1, highlightthickness=1,
            highlightcolor=self.theme.palette["primary"],
            highlightbackground=self.theme.palette["input_border"]
        )
        self.groups_text.pack(fill=tk.X, pady=(0, 8))
        self.groups_text.bind("<KeyRelease>", self._update_group_count)

        placeholder = tk.Label(group_inner, text="Enter group names, one per line",
                               font=("Segoe UI", 9), bg=self.theme.palette["card_bg"],
                               fg=self.theme.palette["text_secondary"])
        placeholder.pack(anchor=tk.W)

        # Message Composer Section
        msg_card = ttk.Frame(left_col, style="Card.TFrame")
        msg_card.pack(fill=tk.X, pady=(0, 12))

        msg_inner = ttk.Frame(msg_card, style="Card.TFrame")
        msg_inner.pack(fill=tk.X, padx=16, pady=16)

        tk.Label(msg_inner, text="✉️ Message Composer", font=("Segoe UI", 14, "bold"),
                 bg=self.theme.palette["card_bg"], fg=self.theme.palette["card_fg"]).pack(anchor=tk.W, pady=(0, 8))

        self.message_var = tk.StringVar()
        self.message_var.set("Hi How Are You...")
        msg_entry = tk.Entry(msg_inner, textvariable=self.message_var, font=("Segoe UI", 11),
                             bg=self.theme.palette["input_bg"], fg=self.theme.palette["input_fg"],
                             relief="flat", borderwidth=1, highlightthickness=1,
                             highlightcolor=self.theme.palette["primary"],
                             highlightbackground=self.theme.palette["input_border"])
        msg_entry.pack(fill=tk.X, pady=(0, 4))
        msg_entry.bind("<KeyRelease>", self._update_char_count)

        msg_meta = ttk.Frame(msg_inner, style="TFrame")
        msg_meta.pack(fill=tk.X, pady=(2, 8))
        self.char_count_label = tk.Label(msg_meta, text="0 characters", font=("Segoe UI", 8),
                                         bg=self.theme.palette["card_bg"],
                                         fg=self.theme.palette["text_secondary"])
        self.char_count_label.pack(side=tk.LEFT)
        self.msg_preview_label = tk.Label(msg_meta, text="Preview: ...", font=("Segoe UI", 8, "italic"),
                                          bg=self.theme.palette["card_bg"],
                                          fg=self.theme.palette["text_secondary"])
        self.msg_preview_label.pack(side=tk.RIGHT)

        # Action Toolbar
        action_frame = ttk.Frame(left_col, style="TFrame")
        action_frame.pack(fill=tk.X, pady=(0, 12))

        self.start_btn = GradientButton(action_frame, text="🚀 Start Sending",
                                        command=self.start_process,
                                        width=140, height=40, color1="#6366F1", color2="#8B5CF6")
        self.start_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.stop_btn = GradientButton(action_frame, text="⏹️ Stop",
                                       command=self.stop_process,
                                       width=100, height=40, color1="#EF4444", color2="#DC2626")
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 8))
        self.stop_btn.config(state=tk.DISABLED)

        self.clear_log_btn = ttk.Button(action_frame, text="🗑️ Clear Log", command=self.clear_log,
                                        style="TButton")
        self.clear_log_btn.pack(side=tk.RIGHT, padx=(0, 4))
        self.export_log_btn = ttk.Button(action_frame, text="💾 Export Log", command=self.export_log,
                                         style="TButton")
        self.export_log_btn.pack(side=tk.RIGHT)

        # Right column: Progress Dashboard + Activity Console
        right_col = ttk.Frame(content, style="TFrame")
        right_col.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(8, 0))

        # Progress Dashboard
        progress_card = ttk.Frame(right_col, style="Card.TFrame")
        progress_card.pack(fill=tk.X, pady=(0, 12))

        progress_inner = ttk.Frame(progress_card, style="Card.TFrame")
        progress_inner.pack(fill=tk.X, padx=16, pady=16)

        tk.Label(progress_inner, text="📈 Progress Dashboard", font=("Segoe UI", 14, "bold"),
                 bg=self.theme.palette["card_bg"], fg=self.theme.palette["card_fg"]).pack(anchor=tk.W, pady=(0, 12))

        ring_frame = ttk.Frame(progress_inner, style="TFrame")
        ring_frame.pack(fill=tk.X, pady=8)

        self.progress_canvas = tk.Canvas(ring_frame, width=100, height=100,
                                         bg=self.theme.palette["card_bg"], highlightthickness=0)
        self.progress_canvas.pack(side=tk.LEFT, padx=(0, 16))

        self.progress_percent = tk.Label(ring_frame, text="0%", font=("Segoe UI", 18, "bold"),
                                         bg=self.theme.palette["card_bg"], fg=self.theme.palette["primary"])
        self.progress_percent.place(in_=self.progress_canvas, anchor="center",
                                    relx=0.5, rely=0.5)

        info_frame = ttk.Frame(ring_frame, style="TFrame")
        info_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.current_group_label = tk.Label(info_frame, text="Not started", font=("Segoe UI", 11),
                                            bg=self.theme.palette["card_bg"],
                                            fg=self.theme.palette["card_fg"])
        self.current_group_label.pack(anchor=tk.W)

        self.progress_text = tk.Label(info_frame, text="0 / 0 groups", font=("Segoe UI", 9),
                                      bg=self.theme.palette["card_bg"],
                                      fg=self.theme.palette["text_secondary"])
        self.progress_text.pack(anchor=tk.W)

        runtime_frame = ttk.Frame(progress_inner, style="TFrame")
        runtime_frame.pack(fill=tk.X, pady=(8, 0))
        self.runtime_label = tk.Label(runtime_frame, text="⏱️ Runtime: 00:00:00",
                                      font=("Segoe UI", 9), bg=self.theme.palette["card_bg"],
                                      fg=self.theme.palette["text_secondary"])
        self.runtime_label.pack(side=tk.LEFT)
        self.eta_label = tk.Label(runtime_frame, text="⏳ ETA: --",
                                  font=("Segoe UI", 9), bg=self.theme.palette["card_bg"],
                                  fg=self.theme.palette["text_secondary"])
        self.eta_label.pack(side=tk.RIGHT)

        # Activity Console
        log_card = ttk.Frame(right_col, style="Card.TFrame")
        log_card.pack(fill=tk.BOTH, expand=True)

        log_inner = ttk.Frame(log_card, style="Card.TFrame")
        log_inner.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        log_header = ttk.Frame(log_inner, style="TFrame")
        log_header.pack(fill=tk.X, pady=(0, 8))
        tk.Label(log_header, text="📝 Activity Console", font=("Segoe UI", 14, "bold"),
                 bg=self.theme.palette["card_bg"], fg=self.theme.palette["card_fg"]).pack(side=tk.LEFT)

        search_frame = ttk.Frame(log_header, style="TFrame")
        search_frame.pack(side=tk.RIGHT)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=15,
                                 font=("Segoe UI", 9))
        search_entry.pack(side=tk.LEFT, padx=(0, 4))
        search_entry.bind("<KeyRelease>", self._filter_logs)
        tk.Label(search_frame, text="🔍", font=("Segoe UI", 10),
                 bg=self.theme.palette["card_bg"]).pack(side=tk.LEFT)

        self.auto_scroll_var = tk.BooleanVar(value=True)
        auto_scroll_cb = ttk.Checkbutton(search_frame, text="Auto-scroll",
                                         variable=self.auto_scroll_var,
                                         style="TCheckbutton")
        auto_scroll_cb.pack(side=tk.LEFT, padx=(8, 0))

        self.log_text = scrolledtext.ScrolledText(
            log_inner, height=10, font=("Consolas", 9),
            bg=self.theme.palette["log_bg"], fg=self.theme.palette["log_fg"],
            wrap=tk.WORD, relief="flat", borderwidth=1,
            highlightthickness=1, highlightcolor=self.theme.palette["primary"],
            highlightbackground=self.theme.palette["input_border"]
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

        self.log_text.tag_config('info', foreground=self.theme.palette["primary"])
        self.log_text.tag_config('success', foreground=self.theme.palette["success"])
        self.log_text.tag_config('error', foreground=self.theme.palette["danger"])
        self.log_text.tag_config('warning', foreground=self.theme.palette["warning"])
        self.log_text.tag_config('time', foreground=self.theme.palette["text_secondary"])
        self.log_text.tag_config('highlight', foreground=self.theme.palette["accent"], font=("Consolas", 10, "bold"))

        self.add_log("💬 Welcome to WhatsApp Group Messenger Pro", "highlight")
        self.add_log("Ready to send messages to your groups.", "info")

        self._update_group_count()

    def _update_license_display(self):
        """Update UI elements with license information."""
        valid, days, act_date, exp_date, key = LicenseManager.check_license()
        if valid:
            self.license_badge.config(text=f"✅ {days} days left", bg=self.theme.palette["success"])
            self.license_status_label.config(text="Active", fg=self.theme.palette["success"])
            self.days_label.config(text=f"{days} days remaining")
            if exp_date:
                self.expiry_label.config(text=f"Expires: {exp_date.strftime('%Y-%m-%d')}")
            else:
                self.expiry_label.config(text="Expires: N/A")
        else:
            self.license_badge.config(text="❌ Expired", bg=self.theme.palette["danger"])
            self.license_status_label.config(text="Expired", fg=self.theme.palette["danger"])
            self.days_label.config(text="0 days remaining")
            if exp_date:
                self.expiry_label.config(text=f"Expired on: {exp_date.strftime('%Y-%m-%d')}")
            else:
                self.expiry_label.config(text="Expires: N/A")

    def _toggle_theme(self):
        self.theme.toggle_theme()
        self.theme_btn.config(text="☀️" if self.theme.current_theme == "dark" else "🌙")
        # Update license display (colours change)
        self._update_license_display()
        # For simplicity, we'll not recursively update all widgets; but we refresh style.

    def _bind_shortcuts(self):
        self.root.bind("<Control-Return>", lambda e: self.start_process())
        self.root.bind("<Control-l>", lambda e: self.clear_log())
        self.root.bind("<Control-s>", lambda e: self.export_log())
        self.root.bind("<Escape>", lambda e: self.stop_process())

    def _update_group_count(self, event=None):
        groups = self.groups_text.get("1.0", tk.END).strip().splitlines()
        count = len([g for g in groups if g.strip()])
        self.group_count_badge.config(text=f"{count} groups")
        self.total_groups = count
        self.dash_total_groups_value.config(text=str(count))

    def _update_char_count(self, event=None):
        count = len(self.message_var.get())
        self.char_count_label.config(text=f"{count} characters")
        preview = self.message_var.get()
        if len(preview) > 30:
            preview = preview[:30] + "..."
        self.msg_preview_label.config(text=f"Preview: {preview}")

    def _filter_logs(self, event=None):
        search = self.search_var.get().strip()
        self.log_text.tag_remove("search", "1.0", tk.END)
        if search:
            start = "1.0"
            while True:
                pos = self.log_text.search(search, start, nocase=True, stopindex=tk.END)
                if not pos:
                    break
                end = f"{pos}+{len(search)}c"
                self.log_text.tag_add("search", pos, end)
                start = end
            self.log_text.tag_config("search", background="yellow", foreground="black")

    def _update_progress_ring(self, percentage):
        self.progress_canvas.delete("ring")
        coords = (10, 10, 90, 90)
        extent = 360 * (percentage / 100)
        self.progress_canvas.create_arc(coords, start=90, extent=-extent, width=8,
                                        style="arc", outline=self.theme.palette["primary"],
                                        tags="ring")
        self.progress_percent.config(text=f"{int(percentage)}%")

    # ----- STATUS UPDATES (from original) -----
    def update_status(self, text, status_type='info'):
        colors = {
            'info': self.theme.palette["primary"],
            'success': self.theme.palette["success"],
            'error': self.theme.palette["danger"],
            'warning': self.theme.palette["warning"]
        }
        self.dash_current_status_value.config(text=text, fg=colors.get(status_type, "black"))
        self.root.update_idletasks()

    def update_progress(self, current, total):
        if total > 0:
            percentage = (current / total) * 100
            self._update_progress_ring(percentage)
            self.progress_text.config(text=f"{current} / {total} groups")
            self.root.update_idletasks()

    def update_current_group(self, group_name, index, total):
        self.current_group_label.config(text=f"📤 Processing: {group_name} ({index}/{total})")
        self.root.update_idletasks()

    def add_log(self, message, log_type='info', timestamp=True):
        if timestamp:
            time_str = datetime.now().strftime("%H:%M:%S")
            self.log_text.insert(tk.END, f"[{time_str}] ", 'time')
        self.log_text.insert(tk.END, f"{message}\n", log_type)
        if self.auto_scroll_var.get():
            self.log_text.see(tk.END)
        self.root.update_idletasks()

    def clear_log(self):
        self.log_text.delete('1.0', tk.END)
        self.add_log("🗑️ Log cleared", 'info')

    def export_log(self):
        from tkinter import filedialog
        file_path = filedialog.asksaveasfilename(defaultextension=".txt",
                                                 filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if file_path:
            content = self.log_text.get("1.0", tk.END)
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.add_log(f"💾 Log exported to {file_path}", 'success')
            except Exception as e:
                self.add_log(f"❌ Failed to export log: {e}", 'error')

    # ----- CONTROL METHODS (unchanged logic) -----
    def stop_process(self):
        self.is_running = False
        self.stop_btn.config(state=tk.DISABLED)
        self.start_btn.config(state=tk.NORMAL)
        self.add_log("⏹️ Process stopped by user", 'warning')
        self.update_status("⚠️ Process stopped", 'warning')

    def start_process(self):
        groups_text = self.groups_text.get("1.0", tk.END).strip()
        if not groups_text:
            messagebox.showerror("Error", "Please enter at least one group name.")
            return

        groups = [g.strip() for g in groups_text.splitlines() if g.strip()]
        message = self.message_var.get().strip()

        if not message:
            messagebox.showerror("Error", "Please enter a message.")
            return

        if len(groups) == 0:
            messagebox.showerror("Error", "No valid group names entered.")
            return

        self.clear_log()
        self.add_log("🚀 Starting automation...", 'highlight')
        self.add_log(f"📋 Groups to send to: {', '.join(groups)}", 'info')
        self.add_log(f"📝 Message: \"{message}\"", 'info')

        self.is_running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self._update_progress_ring(0)
        self.progress_percent.config(text="0%")
        self.progress_text.config(text=f"0 / {len(groups)} groups")
        self.dash_sent_successfully_value.config(text="0")
        self.dash_failed_value.config(text="0")
        self.sent_success = 0
        self.sent_failed = 0
        self.start_time = datetime.now()
        self._update_runtime()

        threading.Thread(
            target=self.run_automation,
            args=(groups, message),
            daemon=True
        ).start()

    def _update_runtime(self):
        if self.is_running and self.start_time:
            elapsed = datetime.now() - self.start_time
            hours, rem = divmod(elapsed.seconds, 3600)
            minutes, seconds = divmod(rem, 60)
            self.runtime_label.config(text=f"⏱️ Runtime: {hours:02d}:{minutes:02d}:{seconds:02d}")
            self.root.after(1000, self._update_runtime)

    # ----- ORIGINAL AUTOMATION METHODS (unchanged) -----
    def run_automation(self, groups, message):
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(
                self.send_whatsapp_messages(groups, message)
            )
        except Exception as e:
            self.add_log(f"❌ Automation error: {str(e)}", 'error')
            self.update_status("❌ Automation failed", 'error')
        finally:
            loop.close()
            self.root.after(0, self.cleanup_ui)

    async def send_whatsapp_messages(self, groups, message):
        async with async_playwright() as p:
            try:
                user_data_dir = "./whatsapp_session"

                self.add_log("🌐 Launching browser...", 'info')
                browser = await p.chromium.launch_persistent_context(
                    user_data_dir=user_data_dir,
                    headless=False,
                    args=['--disable-blink-features=AutomationControlled']
                )

                page = browser.pages[0] if browser.pages else await browser.new_page()

                self.add_log("📱 Opening WhatsApp Web...", 'info')
                await page.goto("https://web.whatsapp.com/")

                try:
                    await page.wait_for_timeout(3000)
                    if await page.query_selector('div[data-testid="chat-list"]'):
                        self.add_log("✅ Session restored! Already logged in.", 'success')
                    else:
                        self.add_log("📱 Scan QR code (first time only)", 'warning')
                        await page.wait_for_selector('div[data-testid="chat-list"]', timeout=120000)
                        self.add_log("✅ Login successful! Session saved.", 'success')
                except Exception as e:
                    self.add_log(f"❌ Login error: {str(e)}", 'error')
                    await browser.close()
                    return

                try:
                    await page.click('button[aria-label="Chats"]', timeout=3000)
                except:
                    pass

                self.add_log(f"📤 Starting to send to {len(groups)} groups...", 'info')

                total_groups = len(groups)
                successful = 0
                failed = 0

                for idx, group_name in enumerate(groups, 1):
                    if not self.is_running:
                        self.add_log("⏹️ Process stopped by user", 'warning')
                        break

                    self.update_current_group(group_name, idx, total_groups)
                    self.update_progress(idx - 1, total_groups)

                    try:
                        self.add_log(f"🔍 Searching for group: '{group_name}'", 'info')

                        try:
                            await page.click('button[aria-label="Search"]', timeout=3000)
                        except:
                            try:
                                await page.click('div[data-testid="chat-list-search"]', timeout=3000)
                            except:
                                await page.keyboard.press("Control+F")

                        await page.wait_for_timeout(500)

                        search_input = None
                        try:
                            search_input = await page.wait_for_selector('div[data-testid="chat-list-search"] input', timeout=3000)
                        except:
                            try:
                                search_input = await page.wait_for_selector('input[placeholder*="Search"]', timeout=3000)
                            except:
                                search_input = await page.wait_for_selector('input[type="text"]', timeout=3000)

                        if search_input:
                            await search_input.click()
                            await search_input.fill("")
                            await search_input.fill(group_name)
                            await page.wait_for_timeout(2000)
                        else:
                            raise Exception("Could not find search input")

                        group_found = False

                        try:
                            group_selector = f'div[data-testid="chat-list"] div[title="{group_name}"]'
                            if await page.locator(group_selector).count() > 0:
                                await page.click(group_selector, timeout=3000)
                                group_found = True
                                self.add_log(f"✅ Found by exact title: '{group_name}'", 'success')
                        except:
                            pass

                        if not group_found:
                            try:
                                chat_items = await page.query_selector_all('div[data-testid="chat-list"] div[role="row"]')
                                for item in chat_items:
                                    text_content = await item.text_content()
                                    if text_content and group_name in text_content:
                                        await item.click()
                                        group_found = True
                                        self.add_log(f"✅ Found by text match: '{group_name}'", 'success')
                                        break
                            except:
                                pass

                        if not group_found:
                            try:
                                elements = await page.query_selector_all(f'text="{group_name}"')
                                for elem in elements:
                                    if await elem.is_visible():
                                        await elem.click()
                                        group_found = True
                                        self.add_log(f"✅ Found by text element: '{group_name}'", 'success')
                                        break
                            except:
                                pass

                        if not group_found:
                            raise Exception(f"Group '{group_name}' not found - check the exact name in WhatsApp")

                        await page.wait_for_timeout(1500)

                        self.add_log(f"✉️ Sending message to '{group_name}'", 'info')

                        compose_box = None
                        try:
                            compose_box = await page.wait_for_selector('div[data-testid="conversation-compose-box-input"]', timeout=5000)
                        except:
                            try:
                                compose_box = await page.wait_for_selector('div[contenteditable="true"]', timeout=5000)
                            except:
                                compose_box = await page.wait_for_selector('div[role="textbox"]', timeout=5000)

                        if compose_box:
                            await compose_box.click()
                            await compose_box.fill(message)
                            await page.keyboard.press("Enter")
                            successful += 1
                            self.add_log(f"✅ Message sent to '{group_name}'", 'success')
                            self.dash_sent_successfully_value.config(text=str(successful))
                        else:
                            raise Exception("Could not find message input box")

                    except Exception as e:
                        failed += 1
                        self.add_log(f"❌ Failed for '{group_name}': {str(e)}", 'error')
                        self.dash_failed_value.config(text=str(failed))

                    self.update_progress(idx, total_groups)

                    if idx < total_groups:
                        await page.wait_for_timeout(3000)

                self.update_progress(total_groups, total_groups)
                self.add_log("=" * 50, 'info')
                self.add_log("📊 FINAL SUMMARY", 'highlight')
                self.add_log(f"   ✅ Successful: {successful}", 'success')
                self.add_log(f"   ❌ Failed: {failed}", 'error' if failed > 0 else 'info')
                self.add_log("=" * 50, 'info')

                if successful > 0:
                    self.update_status(f"✅ Completed! Sent to {successful} groups", 'success')
                else:
                    self.update_status("❌ No messages sent. Check group names.", 'error')

                await page.wait_for_timeout(3000)
                await browser.close()

            except Exception as e:
                self.add_log(f"❌ Critical error: {str(e)}", 'error')
                self.update_status("❌ Automation failed", 'error')
                import traceback
                self.add_log(traceback.format_exc(), 'error')

    def cleanup_ui(self):
        self.is_running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.current_group_label.config(text="Not started")
        self.progress_text.config(text="0 / 0 groups")
        self._update_progress_ring(0)
        self.progress_percent.config(text="0%")
        self.runtime_label.config(text="⏱️ Runtime: 00:00:00")
        self.eta_label.config(text="⏳ ETA: --")

# ==============================================================
# LAUNCH SEQUENCE
# ==============================================================
def launch_main_app():
    root = tk.Tk()
    app = WhatsAppGroupSender(root)
    root.mainloop()

if __name__ == "__main__":
    # Check license validity
    valid, days, act_date, exp_date, key = LicenseManager.check_license()

    if valid:
        # License is active – launch main app directly
        root = tk.Tk()
        app = WhatsAppGroupSender(root, license_info={
            'days_left': days,
            'activation_date': act_date,
            'expiry_date': exp_date,
            'key': key
        })
        root.mainloop()
    else:
        # License missing or expired – show login
        login_root = tk.Tk()
        login_app = LoginWindow(login_root, launch_main_app)
        login_root.mainloop()