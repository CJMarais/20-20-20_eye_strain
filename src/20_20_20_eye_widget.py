import json
import math
import os
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

APP_NAME = "202020EyeStrain"


def format_time(total_seconds: int) -> str:
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes:02d}:{seconds:02d}"
APP_DIR = Path.home() / "AppData" / "Local" / APP_NAME
SETTINGS_FILE = APP_DIR / "settings.json"
STARTUP_DIR = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
STARTUP_FILE = STARTUP_DIR / f"{APP_NAME}.cmd"


class EyeWidget:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("20-20-20")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="#f8fafc")

        self.work_minutes = 20
        self.break_seconds = 20
        self.is_running = False
        self.mode = "work"
        self.time_left = 20 * 60
        self.cycles_completed = 0
        self.desktop_alerts = True
        self.sound_enabled = True
        self.volume = 35
        self.auto_start_next = False
        self.show_menu = False
        self.show_controls = False
        self.is_pinned = True
        self.corner = "BR"
        self.after_id = None
        self.dragging = False
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.win_start_x = 0
        self.win_start_y = 0

        self._load_settings()
        self._build_ui()
        self._apply_corner(force=True)
        self._refresh_display()
        self._bind_drag()

        # --- AUTO START ---
        self.is_running = True
        self._tick()

    def _build_ui(self) -> None:
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        self.style.configure(
            "Widget.Horizontal.TProgressbar",
            thickness=6,
            troughcolor="#e2e8f0",
            borderwidth=0,
            lightcolor="#2563eb",
            darkcolor="#2563eb",
            background="#2563eb",
        )

        self.root_frame = tk.Frame(self.root, bg="#ffffff", bd=1, relief="solid")
        self.root_frame.pack(padx=4, pady=4)

        self.header = tk.Frame(self.root_frame, bg="#ffffff")
        self.header.pack(fill="x", padx=4, pady=(4, 2))

        self.left_header = tk.Frame(self.header, bg="#ffffff")
        self.left_header.pack(side="left")

        self.eye_label = tk.Label(
            self.left_header,
            text="◉",
            bg="#e2e8f0",
            fg="#0f172a",
            width=2,
            font=("Arial", 8, "bold"),
            padx=0,
            pady=0,
        )
        self.eye_label.pack(side="left", padx=(0, 3))

        self.status_label = tk.Label(
            self.left_header,
            text="W",
            bg="#e2e8f0",
            fg="#0f172a",
            font=("Arial", 7, "bold"),
            padx=3,
            pady=0,
        )
        self.status_label.pack(side="left")

        self.right_header = tk.Frame(self.header, bg="#ffffff")
        self.right_header.pack(side="right")

        self.cycles_label = tk.Label(
            self.right_header,
            text="0",
            bg="#ffffff",
            fg="#64748b",
            font=("Arial", 7),
        )
        self.cycles_label.pack(side="left", padx=(0, 3))

        self.pin_button = tk.Button(
            self.right_header,
            text="📌",
            command=self._toggle_pin,
            width=2,
            font=("Segoe UI Emoji", 7),
            relief="flat",
            bd=0,
            bg="#ffffff",
            activebackground="#f1f5f9",
        )
        self.pin_button.pack(side="left")

        self.close_button = tk.Button(
            self.right_header,
            text="✕",
            command=self.root.destroy,
            width=2,
            font=("Arial", 7),
            relief="flat",
            bd=0,
            bg="#ffffff",
            activebackground="#f1f5f9",
        )
        self.close_button.pack(side="left")

        self.display_frame = tk.Frame(self.root_frame, bg="#ffffff", bd=1, relief="solid")
        self.display_frame.pack(fill="x", padx=4, pady=2)

        self.time_label = tk.Label(
            self.display_frame,
            text="20:00",
            bg="#ffffff",
            fg="#0f172a",
            font=("Arial", 16, "bold"),
        )
        self.time_label.pack(padx=8, pady=(6, 2))

        self.progress = ttk.Progressbar(
            self.display_frame,
            orient="horizontal",
            mode="determinate",
            length=120,
            style="Widget.Horizontal.TProgressbar",
        )
        self.progress.pack(fill="x", padx=6, pady=(0, 6))

        self.controls_frame = tk.Frame(self.root_frame, bg="#ffffff")
        self.controls_frame.pack(fill="x", padx=4, pady=(2, 4))

        self.start_button = self._make_button(self.controls_frame, "▶", self._start_pause, "#dbeafe")
        self.reset_button = self._make_button(self.controls_frame, "↺", self._reset, "#e2e8f0")
        self.skip_button = self._make_button(self.controls_frame, "⏭", self._skip_phase, "#ffffff")
        self.sound_button = self._make_button(self.controls_frame, "🔊", self._toggle_sound, "#ffffff")
        self.menu_button = self._make_button(self.controls_frame, "⚙", self._toggle_menu, "#ffffff")

        self.menu_frame = tk.Frame(self.root_frame, bg="#f8fafc", bd=1, relief="solid")
        self._build_menu()

        self.root.bind("<Enter>", lambda _e: self._set_hover(True))
        self.root.bind("<Leave>", lambda _e: self._set_hover(False))
        self._update_controls_visibility()

    def _make_button(self, parent: tk.Widget, text: str, command, bg: str) -> tk.Button:
        button = tk.Button(
            parent,
            text=text,
            command=command,
            width=2,
            font=("Segoe UI Emoji", 8),
            relief="flat",
            bd=0,
            bg=bg,
            activebackground="#f1f5f9",
        )
        button.pack(side="left", padx=1)
        return button

    def _build_menu(self) -> None:
        row1 = tk.Frame(self.menu_frame, bg="#f8fafc")
        row1.pack(fill="x", padx=4, pady=(4, 2))

        tk.Label(row1, text="W", bg="#f8fafc", font=("Arial", 7)).grid(row=0, column=0, sticky="w")
        tk.Label(row1, text="B", bg="#f8fafc", font=("Arial", 7)).grid(row=0, column=1, sticky="w", padx=(6, 0))

        self.work_var = tk.StringVar(value=str(self.work_minutes))
        self.break_var = tk.StringVar(value=str(self.break_seconds))

        self.work_entry = tk.Entry(row1, textvariable=self.work_var, width=5, font=("Arial", 7))
        self.work_entry.grid(row=1, column=0, sticky="w")
        self.break_entry = tk.Entry(row1, textvariable=self.break_var, width=5, font=("Arial", 7))
        self.break_entry.grid(row=1, column=1, sticky="w", padx=(6, 0))

        self.work_entry.bind("<FocusOut>", lambda _e: self._update_intervals())
        self.work_entry.bind("<Return>", lambda _e: self._update_intervals())
        self.break_entry.bind("<FocusOut>", lambda _e: self._update_intervals())
        self.break_entry.bind("<Return>", lambda _e: self._update_intervals())

        row2 = tk.Frame(self.menu_frame, bg="#ffffff")
        row2.pack(fill="x", padx=4, pady=2)
        tk.Label(row2, text="Vol", bg="#ffffff", font=("Arial", 7)).pack(side="left")
        self.volume_var = tk.IntVar(value=self.volume)
        self.volume_scale = tk.Scale(
            row2,
            from_=0,
            to=100,
            orient="horizontal",
            variable=self.volume_var,
            command=self._on_volume_change,
            showvalue=False,
            length=80,
            bg="#ffffff",
            highlightthickness=0,
            bd=0,
            sliderlength=10,
        )
        self.volume_scale.pack(side="right", fill="x", expand=True)

        row3 = tk.Frame(self.menu_frame, bg="#ffffff")
        row3.pack(fill="x", padx=4, pady=2)
        tk.Label(row3, text="Notif", bg="#ffffff", font=("Arial", 7)).pack(side="left")
        self.notif_var = tk.BooleanVar(value=self.desktop_alerts)
        tk.Checkbutton(
            row3,
            variable=self.notif_var,
            command=self._toggle_notif,
            bg="#ffffff",
            activebackground="#ffffff",
            highlightthickness=0,
            bd=0,
        ).pack(side="right")

        row4 = tk.Frame(self.menu_frame, bg="#ffffff")
        row4.pack(fill="x", padx=4, pady=2)
        tk.Label(row4, text="Auto", bg="#ffffff", font=("Arial", 7)).pack(side="left")
        self.auto_var = tk.BooleanVar(value=self.auto_start_next)
        tk.Checkbutton(
            row4,
            variable=self.auto_var,
            command=self._toggle_auto,
            bg="#ffffff",
            activebackground="#ffffff",
            highlightthickness=0,
            bd=0,
        ).pack(side="right")

        row5 = tk.Frame(self.menu_frame, bg="#ffffff")
        row5.pack(fill="x", padx=4, pady=(2, 2))
        tk.Label(row5, text="Corner", bg="#ffffff", font=("Arial", 7)).pack(side="left")
        self.corner_var = tk.StringVar(value=self.corner)
        self.corner_combo = ttk.Combobox(
            row5,
            textvariable=self.corner_var,
            values=["BR", "BL", "TR", "TL"],
            width=4,
            state="readonly",
            font=("Arial", 7),
        )
        self.corner_combo.pack(side="right")
        self.corner_combo.bind("<<ComboboxSelected>>", lambda _e: self._set_corner_from_combo())

        row6 = tk.Frame(self.menu_frame, bg="#ffffff")
        row6.pack(fill="x", padx=4, pady=(2, 4))
        self.startup_button = tk.Button(
            row6,
            text="Startup On" if STARTUP_FILE.exists() else "Startup Off",
            command=self._toggle_startup,
            font=("Arial", 7),
            relief="flat",
            bd=0,
            bg="#e2e8f0",
            activebackground="#cbd5e1",
            padx=4,
            pady=1,
        )
        self.startup_button.pack(fill="x")

    def _bind_drag(self) -> None:
        draggable = [self.header, self.left_header, self.right_header, self.eye_label, self.status_label, self.cycles_label]
        for widget in draggable:
            widget.bind("<Button-1>", self._drag_start)
            widget.bind("<B1-Motion>", self._drag_motion)
            widget.bind("<ButtonRelease-1>", self._drag_release)

    def _drag_start(self, event) -> None:
        self.dragging = True
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
        self.root.update_idletasks()
        self.win_start_x = self.root.winfo_x()
        self.win_start_y = self.root.winfo_y()

    def _drag_motion(self, event) -> None:
        if not self.dragging:
            return
        dx = event.x_root - self.drag_start_x
        dy = event.y_root - self.drag_start_y
        self.root.geometry(f"+{self.win_start_x + dx}+{self.win_start_y + dy}")

    def _drag_release(self, _event) -> None:
        if not self.dragging:
            return
        self.dragging = False
        self._snap_to_nearest_corner()

    def _snap_to_nearest_corner(self) -> None:
        self.root.update_idletasks()
        center_x = self.root.winfo_x() + self.root.winfo_width() / 2
        center_y = self.root.winfo_y() + self.root.winfo_height() / 2
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()

        horizontal = "L" if center_x < screen_w / 2 else "R"
        vertical = "T" if center_y < screen_h / 2 else "B"
        self.corner = f"{vertical}{horizontal}"
        self.corner_var.set(self.corner)
        self._apply_corner(force=True)
        self._save_settings()

    def _set_hover(self, hovering: bool) -> None:
        self.show_controls = hovering
        self._update_controls_visibility()

    def _update_controls_visibility(self) -> None:
        visible = self.is_pinned or self.show_controls or self.show_menu
        if visible:
            if not self.controls_frame.winfo_ismapped():
                self.controls_frame.pack(fill="x", padx=4, pady=(2, 4))
        else:
            if self.controls_frame.winfo_ismapped():
                self.controls_frame.pack_forget()

    def _toggle_pin(self) -> None:
        self.is_pinned = not self.is_pinned
        self._update_controls_visibility()
        self._save_settings()

    def _toggle_menu(self) -> None:
        self.show_menu = not self.show_menu
        if self.show_menu:
            self.menu_frame.pack(fill="x", padx=4, pady=(0, 4))
        else:
            self.menu_frame.pack_forget()
        self._update_controls_visibility()

    def _toggle_sound(self) -> None:
        self.sound_enabled = not self.sound_enabled
        self._refresh_display()
        self._save_settings()

    def _toggle_notif(self) -> None:
        self.desktop_alerts = self.notif_var.get()
        self._save_settings()

    def _toggle_auto(self) -> None:
        self.auto_start_next = self.auto_var.get()
        self._save_settings()

    def _on_volume_change(self, _value: str) -> None:
        self.volume = int(self.volume_var.get())
        self._save_settings()

    def _set_corner_from_combo(self) -> None:
        self.corner = self.corner_var.get()
        self._apply_corner(force=True)
        self._save_settings()

    def _apply_corner(self, force: bool = False) -> None:
        self.root.update_idletasks()
        width = self.root.winfo_reqwidth()
        height = self.root.winfo_reqheight()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        margin = 12
        taskbar_buffer = 40

        if self.corner == "BR":
            x = screen_w - width - margin
            y = screen_h - height - margin - taskbar_buffer
        elif self.corner == "BL":
            x = margin
            y = screen_h - height - margin - taskbar_buffer
        elif self.corner == "TR":
            x = screen_w - width - margin
            y = margin
        else:
            x = margin
            y = margin

        if force:
            self.root.geometry(f"+{x}+{y}")

    def _update_intervals(self) -> None:
        try:
            self.work_minutes = max(1, int(self.work_var.get()))
        except ValueError:
            self.work_minutes = 20
        try:
            self.break_seconds = max(5, int(self.break_var.get()))
        except ValueError:
            self.break_seconds = 20

        self.work_var.set(str(self.work_minutes))
        self.break_var.set(str(self.break_seconds))

        if not self.is_running and not self._is_expired():
            self.time_left = self.work_minutes * 60 if self.mode == "work" else self.break_seconds
            self._refresh_display()

        self._save_settings()

    def _is_expired(self) -> bool:
        return self.time_left <= 0

    def _start_pause(self) -> None:
        if self._is_expired():
            self._advance_to_next_phase(start_running=True)
            return

        self.is_running = not self.is_running
        if self.is_running:
            self._tick()
        else:
            self._cancel_after()
        self._refresh_display()

    def _reset(self) -> None:
        self.is_running = False
        self._cancel_after()
        self.mode = "work"
        self.time_left = self.work_minutes * 60
        self.cycles_completed = 0
        self._refresh_display()

    def _skip_phase(self) -> None:
        self._advance_to_next_phase(start_running=True)

    def _advance_to_next_phase(self, start_running: bool) -> None:
        self._cancel_after()
        if self.mode == "break":
            self.cycles_completed += 1

        self.mode = "break" if self.mode == "work" else "work"
        self.time_left = self.break_seconds if self.mode == "break" else self.work_minutes * 60
        self.is_running = start_running

        if self.is_running:
            self._tick()

        self._refresh_display()

    def _tick(self) -> None:
        if not self.is_running:
            return

        if self.time_left > 1:
            self.time_left -= 1
            self._refresh_display()
            self.after_id = self.root.after(1000, self._tick)
            return

        self.time_left = 0
        self.is_running = False
        self._notify_phase_end()

        if self.auto_start_next:
            self._advance_to_next_phase(start_running=True)
        else:
            self._refresh_display()

    def _cancel_after(self) -> None:
        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except tk.TclError:
                pass
            self.after_id = None

    def _notify_phase_end(self) -> None:
        if self.sound_enabled:
            self._beep()
        if self.desktop_alerts:
            title = "Break" if self.mode == "work" else "Work"
            body = "Look about 6 m away for 20 s." if self.mode == "work" else "Break done."
            self._windows_toast(title, body)

    def _beep(self) -> None:
        duration_ms = 250
        freq = int(400 + (self.volume / 100) * 700)
        try:
            import winsound
            winsound.Beep(freq, duration_ms)
        except Exception:
            pass

    def _windows_toast(self, title: str, body: str) -> None:
        # Uses built-in PowerShell to show a Windows notification without extra Python packages.
        script = rf'''
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] > $null
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml("<toast><visual><binding template='ToastGeneric'><text>{title}</text><text>{body}</text></binding></visual></toast>")
$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{APP_NAME}').Show($toast)
'''
        try:
            subprocess.Popen(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-Command",
                    script,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            pass

    def _toggle_startup(self) -> None:
        if STARTUP_FILE.exists():
            try:
                STARTUP_FILE.unlink()
            except OSError:
                pass
        else:
            self._create_startup_launcher()
        self.startup_button.config(text="Startup On" if STARTUP_FILE.exists() else "Startup Off")

    def _create_startup_launcher(self) -> None:
        STARTUP_DIR.mkdir(parents=True, exist_ok=True)
        python_exe = sys.executable
        script_path = Path(__file__).resolve()

        if getattr(sys, "frozen", False):
            target = f'"{Path(sys.executable).resolve()}"'
        else:
            target = f'"{python_exe}" "{script_path}"'

        content = "@echo off\nstart \"\" " + target + "\n"
        STARTUP_FILE.write_text(content, encoding="utf-8")

    def _refresh_display(self) -> None:
        self.time_label.config(text=format_time(self.time_left))
        self.status_label.config(text="W" if self.mode == "work" else "B")
        self.cycles_label.config(text=str(self.cycles_completed))
        self.sound_button.config(text="🔊" if self.sound_enabled else "🔇")
        self.pin_button.config(text="📌" if self.is_pinned else "📍")

        if self.is_running:
            self.start_button.config(text="⏸")
        else:
            self.start_button.config(text="▶")

        if self._is_expired():
            self.display_frame.config(bg="#ef4444")
            self.time_label.config(bg="#ef4444", fg="#ffffff")
        else:
            self.display_frame.config(bg="#ffffff")
            self.time_label.config(bg="#ffffff", fg="#0f172a")

        duration = self.work_minutes * 60 if self.mode == "work" else self.break_seconds
        value = 0 if duration <= 0 else max(0, min(100, ((duration - self.time_left) / duration) * 100))
        self.progress["value"] = value

        self.startup_button.config(text="Startup On" if STARTUP_FILE.exists() else "Startup Off")

    def _load_settings(self) -> None:
        try:
            if SETTINGS_FILE.exists():
                data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                self.work_minutes = int(data.get("work_minutes", 20))
                self.break_seconds = int(data.get("break_seconds", 20))
                self.desktop_alerts = bool(data.get("desktop_alerts", True))
                self.sound_enabled = bool(data.get("sound_enabled", True))
                self.volume = int(data.get("volume", 35))
                self.auto_start_next = bool(data.get("auto_start_next", False))
                self.is_pinned = bool(data.get("is_pinned", True))
                self.corner = str(data.get("corner", "BR"))
                if self.corner not in {"BR", "BL", "TR", "TL"}:
                    self.corner = "BR"
                self.time_left = self.work_minutes * 60
        except Exception:
            pass

    def _save_settings(self) -> None:
        try:
            APP_DIR.mkdir(parents=True, exist_ok=True)
            data = {
                "work_minutes": self.work_minutes,
                "break_seconds": self.break_seconds,
                "desktop_alerts": self.desktop_alerts,
                "sound_enabled": self.sound_enabled,
                "volume": self.volume,
                "auto_start_next": self.auto_start_next,
                "is_pinned": self.is_pinned,
                "corner": self.corner,
            }
            SETTINGS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception:
            pass


def main() -> None:
    root = tk.Tk()
    EyeWidget(root)
    root.mainloop()


if __name__ == "__main__":
    main()

