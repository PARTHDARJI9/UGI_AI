"""
PENTHER PC — Windows Setup Installer (GUI + Silent CLI)
Installs PENTHER_PC into %LOCALAPPDATA%\\PENTHER_PC, creates Desktop & Start Menu
shortcuts, registers Windows Add/Remove Programs uninstall entry, and generates
an uninstaller script.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import threading
import winreg
from pathlib import Path
from tkinter import Tk, StringVar, BooleanVar, filedialog, messagebox
from tkinter import ttk


APP_NAME = "PENTHER PC"
APP_VERSION = "2.0.0"
PUBLISHER = "Parth Darji / UGI AI"
DEFAULT_INSTALL_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "PENTHER_PC"


def find_payload_dir() -> Path | None:
    """Locate the compiled dist/PENTHER_PC folder next to the installer or repo."""
    candidates = [
        Path(sys.executable).resolve().parent / "PENTHER_PC",
        Path(sys.executable).resolve().parent.parent / "dist" / "PENTHER_PC",
        Path(__file__).resolve().parents[1] / "dist" / "PENTHER_PC",
        Path(r"F:\UGI_AI\dist\PENTHER_PC"),
    ]
    for c in candidates:
        if c.is_dir() and (c / "PENTHER_PC.exe").is_file():
            return c
    return None


def create_shortcut(target: Path, shortcut_path: Path, working_dir: Path, icon: Path | None = None):
    shortcut_path.parent.mkdir(parents=True, exist_ok=True)
    icon_line = f'$s.IconLocation = "{icon}"' if icon and icon.is_file() else ""
    ps = (
        f'$ws = New-Object -ComObject WScript.Shell; '
        f'$s = $ws.CreateShortcut("{shortcut_path}"); '
        f'$s.TargetPath = "{target}"; '
        f'$s.WorkingDirectory = "{working_dir}"; '
        f'{icon_line}; '
        f'$s.Save()'
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def register_uninstaller(install_dir: Path, exe_path: Path):
    uninst_bat = install_dir / "Uninstall_PENTHER.bat"
    desktop_lnk = Path.home() / "Desktop" / "PENTHER PC.lnk"
    start_lnk = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "PENTHER PC.lnk"
    uninst_bat.write_text(
        "@echo off\r\n"
        f'del /f /q "{desktop_lnk}" 2>nul\r\n'
        f'del /f /q "{start_lnk}" 2>nul\r\n'
        f'reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\PENTHER_PC" /f 2>nul\r\n'
        f'rmdir /s /q "{install_dir}"\r\n',
        encoding="utf-8",
    )

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\PENTHER_PC"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_NAME)
        winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
        winreg.SetValueEx(key, "Publisher", 0, winreg.REG_SZ, PUBLISHER)
        winreg.SetValueEx(key, "InstallLocation", 0, winreg.REG_SZ, str(install_dir))
        winreg.SetValueEx(key, "DisplayIcon", 0, winreg.REG_SZ, str(exe_path))
        winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, f'"{uninst_bat}"')


def perform_install(
    target_dir: Path,
    make_desktop: bool = True,
    make_start_menu: bool = True,
    progress_cb=None,
) -> Path:
    payload = find_payload_dir()
    if payload is None:
        raise FileNotFoundError("dist/PENTHER_PC/PENTHER_PC.exe not found.")

    if progress_cb:
        progress_cb(15, "Copying PENTHER PC files...")
    target_dir.mkdir(parents=True, exist_ok=True)
    if payload.resolve() != target_dir.resolve():
        shutil.copytree(payload, target_dir, dirs_exist_ok=True)

    exe_path = target_dir / "PENTHER_PC.exe"
    if progress_cb:
        progress_cb(70, "Creating Windows shortcuts...")

    if make_desktop:
        create_shortcut(exe_path, Path.home() / "Desktop" / "PENTHER PC.lnk", target_dir, exe_path)
    if make_start_menu:
        start_dir = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        create_shortcut(exe_path, start_dir / "PENTHER PC.lnk", target_dir, exe_path)

    if progress_cb:
        progress_cb(90, "Registering Windows uninstaller...")
    register_uninstaller(target_dir, exe_path)

    if progress_cb:
        progress_cb(100, "Installation Complete!")
    return exe_path


def run_gui():
    root = Tk()
    root.title("PENTHER PC Setup")
    root.geometry("500x340")
    root.configure(bg="#0B0F17")
    root.resizable(False, False)

    style = ttk.Style()
    style.theme_use("clam")
    style.configure("TProgressbar", troughcolor="#1E293B", background="#38BDF8")

    dir_var = StringVar(value=str(DEFAULT_INSTALL_DIR))
    desk_var = BooleanVar(value=True)
    menu_var = BooleanVar(value=True)
    status_var = StringVar(value="Ready to install PENTHER PC v" + APP_VERSION)

    from tkinter import Label, Entry, Button, Checkbutton, Frame

    Label(root, text="PENTHER PC — Setup Wizard", font=("Segoe UI", 16, "bold"), bg="#0B0F17", fg="#F8FAFC").pack(pady=(18, 4))
    Label(root, text="Install PENTHER AI Desktop Assistant on Windows", font=("Segoe UI", 10), bg="#0B0F17", fg="#94A3B8").pack(pady=(0, 14))

    f1 = Frame(root, bg="#0B0F17")
    f1.pack(fill="x", padx=28)
    Label(f1, text="Install Folder:", bg="#0B0F17", fg="#CBD5E1", font=("Segoe UI", 9, "bold")).pack(anchor="w")
    row = Frame(f1, bg="#0B0F17")
    row.pack(fill="x", pady=4)
    Entry(row, textvariable=dir_var, bg="#111827", fg="#F8FAFC", insertbackground="#F8FAFC", relief="flat", font=("Segoe UI", 10)).pack(side="left", fill="x", expand=True, ipady=6)
    Button(row, text="Browse", command=lambda: dir_var.set(filedialog.askdirectory() or dir_var.get()), bg="#1E293B", fg="#F8FAFC", relief="flat", padx=10).pack(side="left", padx=(8, 0))

    Checkbutton(root, text="Create Desktop Shortcut", variable=desk_var, bg="#0B0F17", fg="#CBD5E1", selectcolor="#111827", activebackground="#0B0F17").pack(anchor="w", padx=28, pady=(10, 2))
    Checkbutton(root, text="Create Start Menu Shortcut", variable=menu_var, bg="#0B0F17", fg="#CBD5E1", selectcolor="#111827", activebackground="#0B0F17").pack(anchor="w", padx=28, pady=(0, 12))

    pbar = ttk.Progressbar(root, orient="horizontal", length=440, mode="determinate")
    pbar.pack(pady=6)
    Label(root, textvariable=status_var, bg="#0B0F17", fg="#38BDF8", font=("Segoe UI", 9)).pack(pady=4)

    def start_install():
        btn_install.config(state="disabled")
        def worker():
            try:
                exe = perform_install(
                    Path(dir_var.get()),
                    desk_var.get(),
                    menu_var.get(),
                    lambda pct, msg: root.after(0, lambda: (pbar.configure(value=pct), status_var.set(msg))),
                )
                root.after(0, lambda: messagebox.showinfo("PENTHER PC", f"Installed successfully!\n{exe}"))
                root.after(0, root.destroy)
            except Exception as exc:
                root.after(0, lambda: (messagebox.showerror("Install Error", str(exc)), btn_install.config(state="normal")))
        threading.Thread(target=worker, daemon=True).start()

    btn_install = Button(root, text="Install PENTHER PC", command=start_install, bg="#2563EB", fg="#FFFFFF", font=("Segoe UI", 11, "bold"), relief="flat", padx=20, pady=8)
    btn_install.pack(pady=14)
    root.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--silent", action="store_true")
    parser.add_argument("--dir", type=str, default=str(DEFAULT_INSTALL_DIR))
    parser.add_argument("--no-shortcuts", action="store_true")
    args = parser.parse_args()
    if args.silent:
        exe = perform_install(Path(args.dir), make_desktop=not args.no_shortcuts, make_start_menu=not args.no_shortcuts)
        print(f"INSTALLED: {exe}")
    else:
        run_gui()
