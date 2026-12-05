#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NeXAS Script Tool GUI
Aplikasi visual khusus engine NeXAS (Da Capo 4 Fortunate Departures, Aquarium, dll)
Mendukung Extract (.binu8 -> .json) dan Insert (.json -> .binu8)
Format JSON:
- Dialog:  {"name": "...", "message": "..."}
- Monolog: {"message": "..."}
"""

import os
import sys
import threading
import traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

# Import engine logic dari paket src/nexas (implementasi) via wrapper root.
import nexas_tool
import ui_translation_tool
import build_full_patch
import exefs_patch_tool
import scenario_title_tool

class NeXASGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("NeXAS Script Tool - (D.C.4 FD / Aquarium)")
        self.geometry("880x810")
        self.minsize(780, 680)

        # Style configuration (Modern Dark Theme)
        self.configure(bg="#1e1e24")
        self.setup_styles()

        # Build UI
        self.create_widgets()

        # Set default paths if available in current directory
        base_dir = Path(os.getcwd())
        script_dir = base_dir / "romfs" / "Script"
        if script_dir.exists():
            self.ext_in_var.set(str(script_dir))
            self.ext_out_var.set(str(base_dir / "romfs" / "Json_New"))
            self.ins_base_var.set(str(script_dir))
            self.ins_json_var.set(str(base_dir / "romfs" / "Json_New"))
            self.ins_out_var.set(str(base_dir / "romfs" / "Script_Mod"))

        # Default UI Translation, Scenario/Notif & Build Patch
        self.ui_out_patch_var.set(str(base_dir / "DC4FD_Indo_Patch"))
        self.sn_out_patch_var.set(str(base_dir / "DC4FD_Indo_Patch"))
        self.bp_out_patch_var.set(str(base_dir / "DC4FD_Indo_Patch"))

        # Prefill CSV terjemahan Indonesia (_id) jika ada
        cfg_id = base_dir / "scratch" / "ui_strings_config_id.csv"
        spm_id = base_dir / "scratch" / "ui_strings_spm_id.csv"
        if cfg_id.exists():
            self.bp_csv_config_var.set(str(cfg_id))
        if spm_id.exists():
            self.bp_csv_spm_var.set(str(spm_id))

    def setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        # Dark theme colors
        bg_dark = "#1e1e24"
        bg_panel = "#282932"
        accent = "#5c7cfa"
        accent_hover = "#4c6ef5"
        fg_white = "#f8f9fa"
        fg_muted = "#adb5bd"

        style.configure(".", background=bg_dark, foreground=fg_white, font=("Segoe UI", 9))
        style.configure("TNotebook", background=bg_dark, borderwidth=0)
        style.configure("TNotebook.Tab", background=bg_panel, foreground=fg_muted, padding=[16, 8], font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", accent)], foreground=[("selected", "#ffffff")])

        style.configure("TFrame", background=bg_dark)
        style.configure("Panel.TFrame", background=bg_panel, relief="flat")
        style.configure("TLabel", background=bg_panel, foreground=fg_white, font=("Segoe UI", 9))
        style.configure("Header.TLabel", background=bg_panel, foreground="#74c0fc", font=("Segoe UI", 11, "bold"))
        style.configure("Title.TLabel", background=bg_dark, foreground="#ffffff", font=("Segoe UI", 16, "bold"))

        style.configure("Primary.TButton", background=accent, foreground="#ffffff", font=("Segoe UI", 10, "bold"), borderwidth=0, padding=8)
        style.map("Primary.TButton", background=[("active", accent_hover), ("disabled", "#495057")])

        style.configure("Browse.TButton", background="#3b3d4a", foreground="#ffffff", font=("Segoe UI", 9), borderwidth=0, padding=4)
        style.map("Browse.TButton", background=[("active", "#4c4f60")])

    def create_widgets(self):
        # Header banner
        top_frame = tk.Frame(self, bg="#1e1e24", pady=12, padx=20)
        top_frame.pack(fill="x")

        title_lbl = tk.Label(top_frame, text="NeXAS Script Tool", font=("Segoe UI", 16, "bold"), fg="#74c0fc", bg="#1e1e24")
        title_lbl.pack(side="left")
        subtitle_lbl = tk.Label(top_frame, text="D.C.4 FD / Circus / GIGA Switch & PC", font=("Segoe UI", 9), fg="#adb5bd", bg="#1e1e24")
        subtitle_lbl.pack(side="left", padx=12, pady=5)

        # Tab Notebook
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="x", padx=20, pady=5)

        # Tab 1: Extract
        self.tab_extract = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_extract, text="  Extract (.binu8 -> .json)  ")
        self.setup_extract_tab()

        # Tab 2: Insert
        self.tab_insert = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_insert, text="  Insert (.json -> .binu8)  ")
        self.setup_insert_tab()

        # Tab 3: UI Translation
        self.tab_ui = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_ui, text="  UI Translation  ")
        self.setup_ui_translation_tab()

        # Tab 4: Judul Scenario & Notifikasi (Merah/Hijau)
        self.tab_scen = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_scen, text="  Scenario & Notifikasi  ")
        self.setup_scenario_notif_tab()

        # Tab 5: Build Patch Lengkap
        self.tab_build = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_build, text="  Build Patch Lengkap  ")
        self.setup_build_patch_tab()

        # Log frame
        log_frame = tk.Frame(self, bg="#1e1e24", padx=20, pady=10)
        log_frame.pack(fill="both", expand=True)

        log_header = tk.Frame(log_frame, bg="#1e1e24")
        log_header.pack(fill="x", pady=(0, 4))
        tk.Label(log_header, text="Execution Log / Output:", font=("Segoe UI", 9, "bold"), fg="#adb5bd", bg="#1e1e24").pack(side="left")

        clear_btn = tk.Button(log_header, text="Clear Log", command=self.clear_log, bg="#282932", fg="#adb5bd", font=("Segoe UI", 8), relief="flat", padx=6)
        clear_btn.pack(side="right")

        # Text Area with Scrollbar
        text_container = tk.Frame(log_frame, bg="#121316", bd=1, relief="solid")
        text_container.pack(fill="both", expand=True)

        self.log_text = tk.Text(text_container, bg="#14151a", fg="#d1d5db", font=("Consolas", 9), wrap="word", relief="flat", insertbackground="white")
        scrollbar = ttk.Scrollbar(text_container, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.log_text.pack(side="left", fill="both", expand=True)

        # Status bar
        self.status_var = tk.StringVar(value="Ready.")
        status_bar = tk.Label(self, textvariable=self.status_var, bg="#121316", fg="#adb5bd", font=("Segoe UI", 9), anchor="w", padx=15, pady=4)
        status_bar.pack(fill="x", side="bottom")

    def setup_extract_tab(self):
        panel = ttk.Frame(self.tab_extract, style="Panel.TFrame", padding=15)
        panel.pack(fill="both", expand=True, padx=4, pady=8)

        # Input Row
        ttk.Label(panel, text="Folder Script (.binu8) / File Input:").grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.ext_in_var = tk.StringVar()
        in_entry = tk.Entry(panel, textvariable=self.ext_in_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid")
        in_entry.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=(0, 10))

        btn_box1 = tk.Frame(panel, bg="#282932")
        btn_box1.grid(row=1, column=1, sticky="w", pady=(0, 10))
        ttk.Button(btn_box1, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.ext_in_var)).pack(side="left", padx=2)
        ttk.Button(btn_box1, text="File...", style="Browse.TButton", command=lambda: self.browse_file(self.ext_in_var, [("NeXAS Script", "*.binu8")])).pack(side="left", padx=2)

        # Output Row
        ttk.Label(panel, text="Folder Output (.json):").grid(row=2, column=0, sticky="w", pady=(0, 4))
        self.ext_out_var = tk.StringVar()
        out_entry = tk.Entry(panel, textvariable=self.ext_out_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid")
        out_entry.grid(row=3, column=0, sticky="ew", padx=(0, 6), pady=(0, 8))

        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.ext_out_var)).grid(row=3, column=1, sticky="w", pady=(0, 8))

        # Extra copy dirs
        ttk.Label(panel, text="Folder Output Tambahan (Salin Ekstra setelah Extract, opsional, pisah ';'):").grid(row=4, column=0, sticky="w", pady=(0, 4))
        self.ext_extra_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.ext_extra_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=5, column=0, sticky="ew", padx=(0, 6), pady=(0, 10))
        ext_ex_box = tk.Frame(panel, bg="#282932")
        ext_ex_box.grid(row=5, column=1, sticky="w", pady=(0, 10))
        ttk.Button(ext_ex_box, text="Tambah...", style="Browse.TButton", command=lambda: self.add_extra_dir(self.ext_extra_var)).pack(side="left", padx=2)
        ttk.Button(ext_ex_box, text="Hapus", style="Browse.TButton", command=lambda: self.ext_extra_var.set("")).pack(side="left", padx=2)

        # Action button
        self.btn_extract = ttk.Button(panel, text="Gas Extract! (.binu8 -> JSON)", style="Primary.TButton", command=self.run_extract)
        self.btn_extract.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(4, 0))

        panel.columnconfigure(0, weight=1)

    def setup_insert_tab(self):
        panel = ttk.Frame(self.tab_insert, style="Panel.TFrame", padding=15)
        panel.pack(fill="both", expand=True, padx=4, pady=8)

        # Base binu8
        ttk.Label(panel, text="Folder Asli (.binu8) Base:").grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.ins_base_var = tk.StringVar()
        base_entry = tk.Entry(panel, textvariable=self.ins_base_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid")
        base_entry.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=(0, 8))

        btn_box2 = tk.Frame(panel, bg="#282932")
        btn_box2.grid(row=1, column=1, sticky="w", pady=(0, 8))
        ttk.Button(btn_box2, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.ins_base_var)).pack(side="left", padx=2)
        ttk.Button(btn_box2, text="File...", style="Browse.TButton", command=lambda: self.browse_file(self.ins_base_var, [("NeXAS Script", "*.binu8")])).pack(side="left", padx=2)

        # Translated JSON
        ttk.Label(panel, text="Folder JSON Terjemahan (Input):").grid(row=2, column=0, sticky="w", pady=(0, 4))
        self.ins_json_var = tk.StringVar()
        json_entry = tk.Entry(panel, textvariable=self.ins_json_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid")
        json_entry.grid(row=3, column=0, sticky="ew", padx=(0, 6), pady=(0, 8))

        btn_box3 = tk.Frame(panel, bg="#282932")
        btn_box3.grid(row=3, column=1, sticky="w", pady=(0, 8))
        ttk.Button(btn_box3, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.ins_json_var)).pack(side="left", padx=2)
        ttk.Button(btn_box3, text="File...", style="Browse.TButton", command=lambda: self.browse_file(self.ins_json_var, [("JSON Files", "*.json")])).pack(side="left", padx=2)

        # Output Mod binu8
        ttk.Label(panel, text="Folder Output (.binu8 Mod / LayeredFS):").grid(row=4, column=0, sticky="w", pady=(0, 4))
        self.ins_out_var = tk.StringVar()
        out_entry = tk.Entry(panel, textvariable=self.ins_out_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid")
        out_entry.grid(row=5, column=0, sticky="ew", padx=(0, 6), pady=(0, 10))

        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.ins_out_var)).grid(row=5, column=1, sticky="w", pady=(0, 8))

        # Extra copy dirs
        ttk.Label(panel, text="Folder Output Tambahan (Salin Ekstra .binu8 setelah Insert, opsional, pisah ';'):").grid(row=6, column=0, sticky="w", pady=(0, 4))
        self.ins_extra_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.ins_extra_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=7, column=0, sticky="ew", padx=(0, 6), pady=(0, 8))
        ins_ex_box = tk.Frame(panel, bg="#282932")
        ins_ex_box.grid(row=7, column=1, sticky="w", pady=(0, 8))
        ttk.Button(ins_ex_box, text="Tambah...", style="Browse.TButton", command=lambda: self.add_extra_dir(self.ins_extra_var)).pack(side="left", padx=2)
        ttk.Button(ins_ex_box, text="Hapus", style="Browse.TButton", command=lambda: self.ins_extra_var.set("")).pack(side="left", padx=2)

        # Word Wrap Row
        wrap_frame = tk.Frame(panel, bg="#282932")
        wrap_frame.grid(row=8, column=0, columnspan=2, sticky="w", pady=(0, 12))

        ttk.Label(wrap_frame, text="Panjang WordWrap (0 = Mati / Rekomendasi 56):").pack(side="left", padx=(0, 8))
        self.ins_wrap_var = tk.IntVar(value=56)
        self.wrap_entry = tk.Entry(wrap_frame, textvariable=self.ins_wrap_var, width=8, font=("Segoe UI", 10, "bold"), bg="#14151a", fg="#74c0fc", insertbackground="white", justify="center", bd=1, relief="solid")
        self.wrap_entry.pack(side="left", ipady=2)

        # Quick preset buttons
        tk.Button(wrap_frame, text="56 (Aman / Rekomendasi)", command=lambda: self.ins_wrap_var.set(56), bg="#3b3d4a", fg="#ffffff", font=("Segoe UI", 8), relief="flat", padx=5).pack(side="left", padx=(8, 2))
        tk.Button(wrap_frame, text="52 (Padat)", command=lambda: self.ins_wrap_var.set(52), bg="#3b3d4a", fg="#adb5bd", font=("Segoe UI", 8), relief="flat", padx=5).pack(side="left", padx=2)
        tk.Button(wrap_frame, text="0 (Mati)", command=lambda: self.ins_wrap_var.set(0), bg="#3b3d4a", fg="#adb5bd", font=("Segoe UI", 8), relief="flat", padx=2).pack(side="left", padx=2)

        # Action button
        self.btn_insert = ttk.Button(panel, text="Gas Insert! (JSON -> .binu8)", style="Primary.TButton", command=self.run_insert)
        self.btn_insert.grid(row=9, column=0, columnspan=2, sticky="ew")

        panel.columnconfigure(0, weight=1)

    # ==================================================
    #  Tab 3: UI Translation (ui_translation_tool.py)
    # ==================================================
    def setup_ui_translation_tab(self):
        panel = ttk.Frame(self.tab_ui, style="Panel.TFrame", padding=12)
        panel.pack(fill="both", expand=True, padx=4, pady=6)
        base_dir = Path(os.getcwd())

        # Baris 0-1: romfs sumber asli & patch tujuan (2 kolom compact)
        ttk.Label(panel, text="Folder romfs Sumber Asli (default: romfs):").grid(row=0, column=0, sticky="w", pady=(0, 2))
        ttk.Label(panel, text="Folder Patch Tujuan (default: DC4FD_Indo_Patch):").grid(row=0, column=2, sticky="w", pady=(0, 2))

        self.ui_romfs_var = tk.StringVar(value=str(base_dir / "romfs"))
        tk.Entry(panel, textvariable=self.ui_romfs_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=1, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.ui_romfs_var)).grid(row=1, column=1, sticky="w", padx=(0, 10), pady=(0, 6))

        self.ui_out_patch_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.ui_out_patch_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=1, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.ui_out_patch_var)).grid(row=1, column=3, sticky="w", pady=(0, 6))

        # Baris 2-3: output Extract/Audit & Export PNG work
        ttk.Label(panel, text="Folder Output Extract UI / Audit PNG (default: scratch):").grid(row=2, column=0, sticky="w", pady=(0, 2))
        ttk.Label(panel, text="Folder Export PNG (default: png_work -> subfolder /src):").grid(row=2, column=2, sticky="w", pady=(0, 2))

        self.ui_extract_out_var = tk.StringVar(value=str(base_dir / "scratch"))
        tk.Entry(panel, textvariable=self.ui_extract_out_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=3, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.ui_extract_out_var)).grid(row=3, column=1, sticky="w", padx=(0, 10), pady=(0, 6))

        self.ui_png_work_var = tk.StringVar(value=str(base_dir / "png_work"))
        tk.Entry(panel, textvariable=self.ui_png_work_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=3, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.ui_png_work_var)).grid(row=3, column=3, sticky="w", pady=(0, 6))

        # Baris 4-5: CSV terjemahan & PNG hasil edit
        ttk.Label(panel, text="CSV Terjemahan Config/SPM (boleh multi-pilih):").grid(row=4, column=0, sticky="w", pady=(0, 2))
        ttk.Label(panel, text="Folder PNG Hasil Edit (default: png_work/edited):").grid(row=4, column=2, sticky="w", pady=(0, 2))

        self.ui_csv_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.ui_csv_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=5, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="CSV...", style="Browse.TButton", command=lambda: self.browse_files(self.ui_csv_var, [("CSV Files", "*.csv")])).grid(row=5, column=1, sticky="w", padx=(0, 10), pady=(0, 6))

        self.ui_png_var = tk.StringVar(value=str(base_dir / "png_work" / "edited"))
        tk.Entry(panel, textvariable=self.ui_png_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=5, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.ui_png_var)).grid(row=5, column=3, sticky="w", pady=(0, 6))

        # Baris 6-7: ExeFS custom path (sumber main, CSV, output main)
        ttk.Label(panel, text="ExeFS Sumber main / Folder Dump (default: scratch/exefs_dump):").grid(row=6, column=0, sticky="w", pady=(0, 2))
        ttk.Label(panel, text="ExeFS CSV & Output Folder (default: scratch/exefs_messages.csv):").grid(row=6, column=2, sticky="w", pady=(0, 2))

        self.ui_exefs_dump_var = tk.StringVar(value=str(base_dir / "scratch" / "exefs_dump"))
        tk.Entry(panel, textvariable=self.ui_exefs_dump_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=7, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        ex_btn = tk.Frame(panel, bg="#282932")
        ex_btn.grid(row=7, column=1, sticky="w", padx=(0, 10), pady=(0, 6))
        ttk.Button(ex_btn, text="Dir", style="Browse.TButton", command=lambda: self.browse_folder(self.ui_exefs_dump_var)).pack(side="left", padx=1)
        ttk.Button(ex_btn, text="File", style="Browse.TButton", command=lambda: self.browse_file(self.ui_exefs_dump_var, [("NSO main", "*"), ("Semua", "*.*")])).pack(side="left", padx=1)

        ex_right = tk.Frame(panel, bg="#282932")
        ex_right.grid(row=7, column=2, columnspan=2, sticky="ew", pady=(0, 6))
        ex_right.columnconfigure(0, weight=1)
        ex_right.columnconfigure(2, weight=1)
        self.ui_exefs_csv_var = tk.StringVar(value=str(base_dir / "scratch" / "exefs_messages.csv"))
        self.ui_exefs_out_var = tk.StringVar(value=str(base_dir / "scratch" / "exefs_patch"))
        tk.Entry(ex_right, textvariable=self.ui_exefs_csv_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=0, column=0, sticky="ew", padx=(0, 3))
        ttk.Button(ex_right, text="CSV", style="Browse.TButton", command=lambda: self.browse_file(self.ui_exefs_csv_var, [("CSV Files", "*.csv")])).grid(row=0, column=1, padx=(0, 6))
        tk.Entry(ex_right, textvariable=self.ui_exefs_out_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=0, column=2, sticky="ew", padx=(0, 3))
        ttk.Button(ex_right, text="Out", style="Browse.TButton", command=lambda: self.browse_folder(self.ui_exefs_out_var)).grid(row=0, column=3)

        # Baris 8-9: Folder Salinan Ekstra UI (opsional)
        ttk.Label(panel, text="Folder Output Tambahan (Salin Ekstra hasil Extract/Export/Apply/Pack, opsional, pisah ';'):").grid(row=8, column=0, columnspan=4, sticky="w", pady=(0, 2))
        self.ui_extra_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.ui_extra_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=9, column=0, columnspan=3, sticky="ew", padx=(0, 4), pady=(0, 6))
        ui_ex_box = tk.Frame(panel, bg="#282932")
        ui_ex_box.grid(row=9, column=3, sticky="w", pady=(0, 6))
        ttk.Button(ui_ex_box, text="+", width=3, style="Browse.TButton", command=lambda: self.add_extra_dir(self.ui_extra_var)).pack(side="left", padx=1)
        ttk.Button(ui_ex_box, text="X", width=3, style="Browse.TButton", command=lambda: self.ui_extra_var.set("")).pack(side="left", padx=1)

        # Tombol aksi (6 mode + ExeFS)
        actions = tk.Frame(panel, bg="#282932")
        actions.grid(row=10, column=0, columnspan=4, sticky="ew", pady=(2, 0))
        actions.columnconfigure((0, 1, 2), weight=1)

        self.ui_buttons = {}
        def add_btn(text, row, col, cmd, primary=True):
            b = ttk.Button(actions, text=text, style="Primary.TButton" if primary else "Browse.TButton", command=cmd)
            b.grid(row=row, column=col, sticky="ew", padx=3, pady=3)
            self.ui_buttons[text.split(" ")[0]] = b

        add_btn("Extract UI (SPM+Config -> CSV)", 0, 0, self.run_ui_extract)
        add_btn("Audit PNG (kandidat teks JP)", 0, 1, self.run_ui_audit)
        add_btn("Export PNG (ke folder work/src)", 0, 2, self.run_ui_export)
        add_btn("Apply Config (CSV -> .datu8)", 1, 0, self.run_ui_apply_config)
        add_btn("Apply SPM (CSV -> .spm)", 1, 1, self.run_ui_apply_spm)
        add_btn("Pack PNG (edited -> patch)", 1, 2, self.run_ui_pack_png, primary=False)
        add_btn("Scan ExeFS (pesan info)", 2, 0, self.run_ui_scan_exefs, primary=False)
        add_btn("ExeFS Apply (CSV -> main)", 2, 1, self.run_ui_apply_exefs, primary=False)
        add_btn("Discover ExeFS (isi CSV otomatis)", 2, 2, self.run_ui_discover_exefs, primary=False)

        hint = ttk.Label(panel, text=(
            "Path default langsung aktif; ubah manual bila ingin keluaran di tempat lain, atau isi 'Folder Output Tambahan' agar tersalin ke keduanya."))
        hint.grid(row=11, column=0, columnspan=4, sticky="w", pady=(4, 0))
        hint.configure(foreground="#adb5bd", font=("Segoe UI", 8))

        panel.columnconfigure(0, weight=1)
        panel.columnconfigure(2, weight=1)

    def _ui_romfs_subpaths(self):
        r = Path(self.ui_romfs_var.get().strip() or (Path(os.getcwd()) / "romfs"))
        return str(r / "System"), str(r / "Config")

    def run_ui_scan_exefs(self):
        dump_dir = self.ui_exefs_dump_var.get().strip()
        csv_path = self.ui_exefs_csv_var.get().strip()
        def task():
            self.log(f"[*] Scan ExeFS: {dump_dir} (CSV: {csv_path}) ...")
            rc = exefs_patch_tool.scan_dump(dump_dir, csv_path, log=self.log)
            if rc == 0:
                self.log(f"[+] Scan selesai. Edit {csv_path} bila ingin revisi.")
        self.ui_thread(self.ui_buttons["Scan"], "Scan ExeFS...", task)

    def run_ui_apply_exefs(self):
        dump_dir = self.ui_exefs_dump_var.get().strip()
        csv_path = self.ui_exefs_csv_var.get().strip()
        out_dir = self.ui_exefs_out_var.get().strip()
        extra_raw = self.ui_extra_var.get().strip()
        def task():
            self.log(f"[*] ExeFS Apply: {csv_path} -> {out_dir} ...")
            res = exefs_patch_tool.patch_dump(dump_dir, csv_path, out_dir, log=self.log)
            if res["ok"]:
                eden_main = Path(os.environ.get("APPDATA", "")) / "eden" / "exefs" / "010081E0161B2000" / "main"
                if Path(os.environ.get("APPDATA", "")).joinpath("eden").exists():
                    import shutil
                    eden_main.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(res["out"], eden_main)
                    self.log("[+] Terpasang ke Eden: %s" % eden_main)
                scenario_title_tool.mirror_plain_file(Path(res["out"]), "main", extra_raw, log=self.log)
                messagebox.showinfo("Sukses", "ExeFS patch dibuat (%d penggantian):\n%s" % (res["total"], res["out"]))
            else:
                messagebox.showwarning("Tidak dipatch", res["reason"] or "Tidak ada yang diganti.")
        self.ui_thread(self.ui_buttons["ExeFS"], "ExeFS Apply...", task)

    def run_ui_discover_exefs(self):
        dump_dir = self.ui_exefs_dump_var.get().strip()
        csv_path = self.ui_exefs_csv_var.get().strip()
        def task():
            self.log(f"[*] Discover ExeFS: memindai {dump_dir} -> {csv_path} ...")
            n = exefs_patch_tool.discover_to_csv(dump_dir, csv_path, log=self.log)
            exefs_patch_tool.write_guide(str(Path(csv_path).parent))
            if n:
                self.log("[+] %d baris BARU di %s" % (n, csv_path))
                messagebox.showinfo("Discover selesai", "%d string baru ditambahkan ke:\n%s\n\nTerjemahan kosong = aman (tidak diganti).\nIsi lalu klik ExeFS Apply." % (n, csv_path))
            else:
                messagebox.showinfo("Discover selesai", "Tidak ada string baru (CSV sudah lengkap / dump tidak ada).")
        self.ui_thread(self.ui_buttons["Discover"], "Discover ExeFS...", task)

    def ui_thread(self, btn, status, task):
        btn.config(state="disabled")
        self.status_var.set(status)

        def wrap():
            try:
                task()
                self.status_var.set("Selesai!")
            except Exception as e:
                self.log(f"[!] Error: {e}")
                self.log(traceback.format_exc())
                self.status_var.set("Error.")
                messagebox.showerror("Error", str(e))
            finally:
                btn.config(state="normal")

        threading.Thread(target=wrap, daemon=True).start()

    def run_ui_extract(self):
        out_dir = self.ui_extract_out_var.get().strip() or str(Path(os.getcwd()) / "scratch")
        spm_dir, cfg_dir = self._ui_romfs_subpaths()
        extra_raw = self.ui_extra_var.get().strip()
        def task():
            self.log(f"[*] Extract UI: {spm_dir} & {cfg_dir} -> {out_dir} ...")
            ui_translation_tool.extract_all(out_dir, spm_dir=spm_dir, cfg_dir=cfg_dir)
            for fn in ("ui_strings_spm.csv", "ui_strings_config.csv"):
                p = Path(out_dir) / fn
                if p.is_file():
                    scenario_title_tool.mirror_plain_file(p, fn, extra_raw, log=self.log)
            self.log(f"[+] Selesai! CSV tersimpan di {out_dir}")
            messagebox.showinfo("Sukses", f"Extract UI selesai! CSV ada di:\n{out_dir}")
        self.ui_thread(self.ui_buttons["Extract"], "Extract UI...", task)

    def run_ui_audit(self):
        out_dir = self.ui_extract_out_var.get().strip() or str(Path(os.getcwd()) / "scratch")
        spm_dir, _ = self._ui_romfs_subpaths()
        extra_raw = self.ui_extra_var.get().strip()
        def task():
            self.log(f"[*] Audit PNG: {spm_dir}/*.png -> {out_dir} ...")
            ui_translation_tool.audit_png(out_dir, spm_dir=spm_dir)
            for fn in ("png_text_audit.csv", "png_text_audit.html"):
                p = Path(out_dir) / fn
                if p.is_file():
                    scenario_title_tool.mirror_plain_file(p, fn, extra_raw, log=self.log)
            self.log(f"[+] Selesai! Buka {Path(out_dir) / 'png_text_audit.html'} untuk review visual.")
            messagebox.showinfo("Sukses", f"Audit PNG selesai!\nLihat: {Path(out_dir) / 'png_text_audit.html'}")
        self.ui_thread(self.ui_buttons["Audit"], "Audit PNG...", task)

    def run_ui_export(self):
        work_dir = self.ui_png_work_var.get().strip() or str(Path(os.getcwd()) / "png_work")
        spm_dir, _ = self._ui_romfs_subpaths()
        extra_raw = self.ui_extra_var.get().strip()
        def task():
            self.log(f"[*] Export PNG kandidat dari {spm_dir} ke {Path(work_dir) / 'src'} ...")
            ui_translation_tool.export_png(work_dir, spm_dir=spm_dir)
            src_sub = Path(work_dir) / "src"
            if extra_raw and src_sub.is_dir():
                exported = [f for f in src_sub.glob("*.png")]
                self._mirror_tree(src_sub, exported, extra_raw)
            messagebox.showinfo("Sukses", f"PNG diekspor ke:\n{src_sub}\n\nEdit lalu jalankan Pack PNG.")
        self.ui_thread(self.ui_buttons["Export"], "Export PNG...", task)

    def run_ui_apply_config(self):
        csvs = [p.strip() for p in self.ui_csv_var.get().split(";") if p.strip() and p.strip().lower().endswith(".csv")]
        if not csvs:
            messagebox.showerror("Error", "Pilih file CSV terjemahan dulu (mis. scratch/ui_strings_config.csv)!")
            return
        _, cfg_dir = self._ui_romfs_subpaths()
        out_patch = self.ui_out_patch_var.get().strip()
        extra_raw = self.ui_extra_var.get().strip()
        def task():
            self.log(f"[*] Apply Config: CSV -> .datu8 di {out_patch} ...")
            ui_translation_tool.apply_config_csv(csvs, out_patch, cfg_dir=cfg_dir)
            cfg_out = Path(out_patch) / "romfs" / "Config"
            if extra_raw and cfg_out.is_dir():
                for f in cfg_out.glob("*.datu8"):
                    scenario_title_tool.mirror_patch_file(f, Path("Config") / f.name, extra_raw, log=self.log)
            messagebox.showinfo("Sukses", f"Config .datu8 diterapkan ke:\n{out_patch}")
        self.ui_thread(self.ui_buttons["Apply"], "Apply Config...", task)

    def run_ui_apply_spm(self):
        csvs = [p.strip() for p in self.ui_csv_var.get().split(";") if p.strip() and p.strip().lower().endswith(".csv")]
        if not csvs:
            messagebox.showerror("Error", "Pilih file CSV terjemahan dulu (mis. scratch/ui_strings_spm.csv)!")
            return
        spm_dir, _ = self._ui_romfs_subpaths()
        out_patch = self.ui_out_patch_var.get().strip()
        extra_raw = self.ui_extra_var.get().strip()
        def task():
            for c in csvs:
                self.log(f"[*] Apply SPM: {c} -> .spm di {out_patch} ...")
                ui_translation_tool.apply_spm_csv(c, out_patch, spm_dir=spm_dir)
            sys_out = Path(out_patch) / "romfs" / "System"
            if extra_raw and sys_out.is_dir():
                for f in sys_out.glob("*.spm"):
                    scenario_title_tool.mirror_patch_file(f, Path("System") / f.name, extra_raw, log=self.log)
            messagebox.showinfo("Sukses", f"SPM diterapkan ke:\n{out_patch}")
        self.ui_thread(self.ui_buttons["Apply"], "Apply SPM...", task)

    def run_ui_pack_png(self):
        edited = self.ui_png_var.get().strip()
        if not edited or not os.path.isdir(edited):
            messagebox.showerror("Error", "Folder PNG hasil edit tidak ditemukan!")
            return
        spm_dir, _ = self._ui_romfs_subpaths()
        out_patch = self.ui_out_patch_var.get().strip()
        extra_raw = self.ui_extra_var.get().strip()
        def task():
            self.log(f"[*] Pack PNG: {edited} -> {out_patch} ...")
            res = ui_translation_tool.pack_png_to_patch(edited, out_patch, log=self.log, spm_dir=spm_dir)
            sys_out = Path(out_patch) / "romfs" / "System"
            if extra_raw and res["packed"] and sys_out.is_dir():
                for f in sys_out.glob("*.png"):
                    scenario_title_tool.mirror_patch_file(f, Path("System") / f.name, extra_raw, log=self.log)
            if res["packed"]:
                messagebox.showinfo("Sukses", f"{res['packed']} PNG dikemas ({res['converted']} dikonversi otomatis) ke:\n{out_patch}")
            else:
                messagebox.showwarning("Tidak ada", "Tidak ada PNG yang dikemas. Cek log.")
        self.ui_thread(self.ui_buttons["Pack"], "Pack PNG...", task)

    # ==================================================
    #  Tab 4: Scenario & Notifikasi (Judul + Error Merah + Toast Hijau)
    # ==================================================
    def setup_scenario_notif_tab(self):
        panel = ttk.Frame(self.tab_scen, style="Panel.TFrame", padding=12)
        panel.pack(fill="both", expand=True, padx=4, pady=6)
        base_dir = Path(os.getcwd())

        # Baris 0-1: romfs sumber & patch tujuan (default bisa langsung dipakai, atau ubah manual)
        ttk.Label(panel, text="Folder romfs Sumber Asli (default: romfs):").grid(row=0, column=0, sticky="w", pady=(0, 2))
        ttk.Label(panel, text="Folder Patch Tujuan (default: DC4FD_Indo_Patch):").grid(row=0, column=2, sticky="w", pady=(0, 2))

        self.sn_romfs_var = tk.StringVar(value=str(base_dir / "romfs"))
        tk.Entry(panel, textvariable=self.sn_romfs_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=1, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.sn_romfs_var)).grid(row=1, column=1, sticky="w", padx=(0, 8), pady=(0, 6))

        self.sn_out_patch_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.sn_out_patch_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=1, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.sn_out_patch_var)).grid(row=1, column=3, sticky="w", pady=(0, 6))

        # Opsi tujuan tambahan (tidak lagi statis-only: path SwitchRECOMP & Eden bisa diubah manual!)
        sr_default = scenario_title_tool.default_switchrecomp_indo()
        sr_fallback = Path(os.environ.get("APPDATA", "")) / "eden" / "load" / scenario_title_tool.TID / "SwitchRECOMP" / "DC4FDSwitch" / "DC4FD_data" / "languages" / "indo"
        self.sn_sync_sr_var = tk.BooleanVar(value=True)
        self.sn_sr_dir_var = tk.StringVar(value=str(sr_default or sr_fallback))
        self.sn_sync_eden_var = tk.BooleanVar(value=True)
        self.sn_eden_romfs_var = tk.StringVar(value=str(scenario_title_tool.default_eden_romfs()))
        self.sn_eden_exefs_var = tk.StringVar(value=str(scenario_title_tool.default_eden_exefs()))

        sync_grid = tk.Frame(panel, bg="#282932")
        sync_grid.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(0, 4))
        sync_grid.columnconfigure(1, weight=1)
        sync_grid.columnconfigure(4, weight=1)

        tk.Checkbutton(
            sync_grid, text="SwitchRECOMP:", variable=self.sn_sync_sr_var,
            bg="#282932", fg="#f8f9fa", selectcolor="#1e1e24",
            activebackground="#282932", activeforeground="#ffffff",
        ).grid(row=0, column=0, sticky="w", padx=(0, 4))
        tk.Entry(sync_grid, textvariable=self.sn_sr_dir_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=0, column=1, sticky="ew", padx=(0, 3))
        ttk.Button(sync_grid, text="Dir", style="Browse.TButton", command=lambda: self.browse_folder(self.sn_sr_dir_var)).grid(row=0, column=2, padx=(0, 8))

        tk.Checkbutton(
            sync_grid, text="Eden RomFS:", variable=self.sn_sync_eden_var,
            bg="#282932", fg="#f8f9fa", selectcolor="#1e1e24",
            activebackground="#282932", activeforeground="#ffffff",
        ).grid(row=0, column=3, sticky="w", padx=(0, 4))
        tk.Entry(sync_grid, textvariable=self.sn_eden_romfs_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=0, column=4, sticky="ew", padx=(0, 3))
        ttk.Button(sync_grid, text="Dir", style="Browse.TButton", command=lambda: self.browse_folder(self.sn_eden_romfs_var)).grid(row=0, column=5)

        ttk.Label(sync_grid, text="Eden ExeFS (bila sync):", font=("Segoe UI", 8)).grid(row=1, column=0, sticky="w", pady=(3, 0))
        tk.Entry(sync_grid, textvariable=self.sn_eden_exefs_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=1, column=1, sticky="ew", padx=(0, 3), pady=(3, 0))
        ttk.Button(sync_grid, text="Dir", style="Browse.TButton", command=lambda: self.browse_folder(self.sn_eden_exefs_var)).grid(row=1, column=2, padx=(0, 8), pady=(3, 0))

        ttk.Label(sync_grid, text="Salinan Ekstra (;):", font=("Segoe UI", 8)).grid(row=1, column=3, sticky="w", pady=(3, 0))
        self.sn_extra_var = tk.StringVar()
        tk.Entry(sync_grid, textvariable=self.sn_extra_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=1, column=4, sticky="ew", padx=(0, 3), pady=(3, 0))
        sn_x_box = tk.Frame(sync_grid, bg="#282932")
        sn_x_box.grid(row=1, column=5, pady=(3, 0))
        ttk.Button(sn_x_box, text="+", width=2, style="Browse.TButton", command=lambda: self.add_extra_dir(self.sn_extra_var)).pack(side="left", padx=1)
        ttk.Button(sn_x_box, text="X", width=2, style="Browse.TButton", command=lambda: self.sn_extra_var.set("")).pack(side="left", padx=1)

        # --- 1. Judul Scenario (replaytitle.png + .spm) ---
        ttk.Label(panel, text="1. Judul Scenario (System/replaytitle.png + .spm):", style="Header.TLabel").grid(row=3, column=0, columnspan=4, sticky="w", pady=(2, 2))
        self.sn_scen_csv_var = tk.StringVar(value=str(base_dir / "scratch" / "scenario_titles.csv"))
        tk.Entry(panel, textvariable=self.sn_scen_csv_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=4, column=0, sticky="ew", padx=(0, 4), pady=(0, 4))
        ttk.Button(panel, text="CSV...", style="Browse.TButton", command=lambda: self.browse_file(self.sn_scen_csv_var, [("CSV Files", "*.csv")])).grid(row=4, column=1, padx=(0, 8), pady=(0, 4))
        scen_btns = tk.Frame(panel, bg="#282932")
        scen_btns.grid(row=4, column=2, columnspan=2, sticky="ew", pady=(0, 4))
        scen_btns.columnconfigure((0, 1, 2), weight=1)
        self.btn_sn_ext_scen = ttk.Button(scen_btns, text="Extract Judul -> CSV", style="Primary.TButton", command=self.run_sn_extract_titles)
        self.btn_sn_ext_scen.grid(row=0, column=0, sticky="ew", padx=2)
        self.btn_sn_bld_scen = ttk.Button(scen_btns, text="Build PNG & SPM", style="Primary.TButton", command=self.run_sn_build_titles)
        self.btn_sn_bld_scen.grid(row=0, column=1, sticky="ew", padx=2)
        ttk.Button(scen_btns, text="Buka CSV", style="Browse.TButton", command=lambda: self.open_local_file(self.sn_scen_csv_var.get())).grid(row=0, column=2, sticky="ew", padx=2)

        # --- 2. Judul Musik / BGM Mode (bgmname + playbgmname + bgmtitle) ---
        ttk.Label(panel, text="2. Judul Musik / BGM Mode (bgmname, playbgmname, bgmtitle):", style="Header.TLabel").grid(row=5, column=0, columnspan=4, sticky="w", pady=(2, 2))
        self.sn_bgm_csv_var = tk.StringVar(value=str(base_dir / "scratch" / "bgm_titles.csv"))
        tk.Entry(panel, textvariable=self.sn_bgm_csv_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=6, column=0, sticky="ew", padx=(0, 4), pady=(0, 4))
        ttk.Button(panel, text="CSV...", style="Browse.TButton", command=lambda: self.browse_file(self.sn_bgm_csv_var, [("CSV Files", "*.csv")])).grid(row=6, column=1, padx=(0, 8), pady=(0, 4))
        bgm_btns = tk.Frame(panel, bg="#282932")
        bgm_btns.grid(row=6, column=2, columnspan=2, sticky="ew", pady=(0, 4))
        bgm_btns.columnconfigure((0, 1, 2), weight=1)
        self.btn_sn_ext_bgm = ttk.Button(bgm_btns, text="Extract BGM -> CSV", style="Primary.TButton", command=self.run_sn_extract_bgm)
        self.btn_sn_ext_bgm.grid(row=0, column=0, sticky="ew", padx=2)
        self.btn_sn_bld_bgm = ttk.Button(bgm_btns, text="Build BGM PNG+SPM", style="Primary.TButton", command=self.run_sn_build_bgm)
        self.btn_sn_bld_bgm.grid(row=0, column=1, sticky="ew", padx=2)
        ttk.Button(bgm_btns, text="Buka CSV", style="Browse.TButton", command=lambda: self.open_local_file(self.sn_bgm_csv_var.get())).grid(row=0, column=2, sticky="ew", padx=2)

        # --- 3. Notif Error Merah & Hijau dari Skrip Sistem (.binu8) ---
        ttk.Label(panel, text="3. Notif Error Merah & Info Hijau Skrip Sistem (replaymode, eventmode, title, system):", style="Header.TLabel").grid(row=7, column=0, columnspan=4, sticky="w", pady=(2, 2))
        self.sn_sys_csv_var = tk.StringVar(value=str(base_dir / "scratch" / "system_notifications.csv"))
        tk.Entry(panel, textvariable=self.sn_sys_csv_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=8, column=0, sticky="ew", padx=(0, 4), pady=(0, 4))
        ttk.Button(panel, text="CSV...", style="Browse.TButton", command=lambda: self.browse_file(self.sn_sys_csv_var, [("CSV Files", "*.csv")])).grid(row=8, column=1, padx=(0, 8), pady=(0, 4))
        sys_btns = tk.Frame(panel, bg="#282932")
        sys_btns.grid(row=8, column=2, columnspan=2, sticky="ew", pady=(0, 4))
        sys_btns.columnconfigure((0, 1, 2), weight=1)
        self.btn_sn_ext_sys = ttk.Button(sys_btns, text="Extract Notif -> CSV", style="Primary.TButton", command=self.run_sn_extract_sysnotif)
        self.btn_sn_ext_sys.grid(row=0, column=0, sticky="ew", padx=2)
        self.btn_sn_app_sys = ttk.Button(sys_btns, text="Apply -> .binu8", style="Primary.TButton", command=self.run_sn_apply_sysnotif)
        self.btn_sn_app_sys.grid(row=0, column=1, sticky="ew", padx=2)
        ttk.Button(sys_btns, text="Buka CSV", style="Browse.TButton", command=lambda: self.open_local_file(self.sn_sys_csv_var.get())).grid(row=0, column=2, sticky="ew", padx=2)

        ttk.Label(panel, text="Output Folder Script_Mod (default: romfs/Script_Mod):", font=("Segoe UI", 8)).grid(row=9, column=0, sticky="w", pady=(0, 4))
        self.sn_script_mod_var = tk.StringVar(value=str(base_dir / "romfs" / "Script_Mod"))
        tk.Entry(panel, textvariable=self.sn_script_mod_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=9, column=2, sticky="ew", padx=(0, 4), pady=(0, 4))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.sn_script_mod_var)).grid(row=9, column=3, sticky="w", pady=(0, 4))

        # --- 4. Notif Hijau Pojok Kiri Bawah & Error Sistem ExeFS (main) ---
        ttk.Label(panel, text="4. Notif Hijau Pojok Kiri Bawah & Error ExeFS (sumber main, CSV, dan folder output):", style="Header.TLabel").grid(row=10, column=0, columnspan=4, sticky="w", pady=(2, 2))
        self.sn_exefs_dump_var = tk.StringVar(value=str(base_dir / "scratch" / "exefs_dump"))
        tk.Entry(panel, textvariable=self.sn_exefs_dump_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=11, column=0, sticky="ew", padx=(0, 4), pady=(0, 4))
        sn_ex_btn = tk.Frame(panel, bg="#282932")
        sn_ex_btn.grid(row=11, column=1, sticky="w", padx=(0, 8), pady=(0, 4))
        ttk.Button(sn_ex_btn, text="Dir", style="Browse.TButton", command=lambda: self.browse_folder(self.sn_exefs_dump_var)).pack(side="left", padx=1)
        ttk.Button(sn_ex_btn, text="File", style="Browse.TButton", command=lambda: self.browse_file(self.sn_exefs_dump_var, [("NSO main", "*"), ("Semua", "*.*")])).pack(side="left", padx=1)

        ex_btns = tk.Frame(panel, bg="#282932")
        ex_btns.grid(row=11, column=2, columnspan=2, sticky="ew", pady=(0, 4))
        ex_btns.columnconfigure((0, 1, 2), weight=1)
        self.btn_sn_ext_exefs = ttk.Button(ex_btns, text="Extract/Scan ExeFS", style="Browse.TButton", command=self.run_sn_extract_exefs)
        self.btn_sn_ext_exefs.grid(row=0, column=0, sticky="ew", padx=2)
        self.btn_sn_app_exefs = ttk.Button(ex_btns, text="Apply ExeFS -> main", style="Primary.TButton", command=self.run_sn_apply_exefs)
        self.btn_sn_app_exefs.grid(row=0, column=1, sticky="ew", padx=2)
        ttk.Button(ex_btns, text="Buka CSV", style="Browse.TButton", command=lambda: self.open_local_file(self.sn_exefs_csv_var.get())).grid(row=0, column=2, sticky="ew", padx=2)

        self.sn_exefs_csv_var = tk.StringVar(value=str(base_dir / "scratch" / "exefs_messages.csv"))
        tk.Entry(panel, textvariable=self.sn_exefs_csv_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=12, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="CSV...", style="Browse.TButton", command=lambda: self.browse_file(self.sn_exefs_csv_var, [("CSV Files", "*.csv")])).grid(row=12, column=1, padx=(0, 8), pady=(0, 6))

        self.sn_exefs_out_var = tk.StringVar(value=str(base_dir / "scratch" / "exefs_patch"))
        tk.Entry(panel, textvariable=self.sn_exefs_out_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=12, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Out...", style="Browse.TButton", command=lambda: self.browse_folder(self.sn_exefs_out_var)).grid(row=12, column=3, sticky="w", pady=(0, 6))

        # --- 5. Gabungkan Jadi Patch Utuh ---
        self.btn_sn_full = ttk.Button(panel, text="Gabungkan Semua -> Build Patch Utuh!", style="Primary.TButton", command=lambda: self.notebook.select(self.tab_build))
        self.btn_sn_full.grid(row=13, column=0, columnspan=4, sticky="ew", pady=(2, 2))

        hint = ttk.Label(panel, text=(
            "Semua path otomatis memakai default dan dapat diubah ke folder kustom / SwitchRECOMP (mis. .../languages/indo/translations/source).\n"
            "Alur: Extract -> Buka & edit CSV ('indonesian_translation') -> Build/Apply -> tab 'Build Patch Lengkap'."))
        hint.grid(row=14, column=0, columnspan=4, sticky="w", pady=(2, 0))
        hint.configure(foreground="#adb5bd", font=("Segoe UI", 8))

        panel.columnconfigure(0, weight=1)
        panel.columnconfigure(2, weight=1)

    def open_local_file(self, path_str):
        p = path_str.strip()
        if not p or not os.path.exists(p):
            messagebox.showerror("Tidak ditemukan", f"File belum ada:\n{p}\n\nJalankan Extract terlebih dahulu.")
            return
        os.startfile(p)

    def run_sn_extract_titles(self):
        csv_p = self.sn_scen_csv_var.get().strip()
        romfs_p = self.sn_romfs_var.get().strip() or None
        extra_raw = self.sn_extra_var.get().strip()
        def task():
            self.log(f"[*] Extract Judul Scenario ({romfs_p or 'romfs'}) -> {csv_p} ...")
            out = scenario_title_tool.extract_scenario_titles_csv(csv_p, preserve_existing=True, romfs_dir=romfs_p, log=self.log)
            scenario_title_tool.mirror_plain_file(out, out.name, extra_raw, log=self.log)
            messagebox.showinfo("Sukses", f"Judul scenario diekspor ke:\n{out}\n\nEdit kolom 'indonesian_translation', lalu klik 'Build PNG & SPM'.")
        self.ui_thread(self.btn_sn_ext_scen, "Extracting judul scenario...", task)

    def run_sn_build_titles(self):
        csv_p = self.sn_scen_csv_var.get().strip()
        romfs_p = self.sn_romfs_var.get().strip() or None
        out_patch = self.sn_out_patch_var.get().strip() or str(Path(os.getcwd()) / "DC4FD_Indo_Patch")
        sr = self.sn_sync_sr_var.get()
        sr_dir = self.sn_sr_dir_var.get().strip() or None
        ed = self.sn_sync_eden_var.get()
        ed_romfs = self.sn_eden_romfs_var.get().strip() or None
        extra_raw = self.sn_extra_var.get().strip()
        def task():
            self.log(f"[*] Rendering ulang replaytitle.png & replaytitle.spm -> {out_patch} ...")
            res = scenario_title_tool.build_scenario_titles(
                csv_path=csv_p,
                out_patch=out_patch,
                romfs_dir=romfs_p,
                sync_switchrecomp=sr,
                switchrecomp_dir=sr_dir,
                sync_eden=ed,
                eden_romfs_dir=ed_romfs,
                extra_dirs=extra_raw,
                log=self.log,
            )
            messagebox.showinfo("Sukses", f"Judul scenario selesai dirender ({res['translated']}/{res['total']})!\n\nPNG & SPM disimpan ke {len(res['targets'])} lokasi.")
        self.ui_thread(self.btn_sn_bld_scen, "Rendering replaytitle.png & .spm...", task)

    def run_sn_extract_bgm(self):
        csv_p = self.sn_bgm_csv_var.get().strip()
        romfs_p = self.sn_romfs_var.get().strip() or None
        extra_raw = self.sn_extra_var.get().strip()
        def task():
            self.log(f"[*] Extract Judul BGM Mode ({romfs_p or 'romfs'}) -> {csv_p} ...")
            out = scenario_title_tool.extract_bgm_titles_csv(csv_p, preserve_existing=True, romfs_dir=romfs_p, log=self.log)
            scenario_title_tool.mirror_plain_file(out, out.name, extra_raw, log=self.log)
            messagebox.showinfo("Sukses", f"Judul BGM Mode diekspor ke:\n{out}\n\nEdit kolom 'indonesian_translation', lalu klik 'Build BGM PNG+SPM'.")
        self.ui_thread(self.btn_sn_ext_bgm, "Extracting judul BGM Mode...", task)

    def run_sn_build_bgm(self):
        csv_p = self.sn_bgm_csv_var.get().strip()
        romfs_p = self.sn_romfs_var.get().strip() or None
        out_patch = self.sn_out_patch_var.get().strip() or str(Path(os.getcwd()) / "DC4FD_Indo_Patch")
        sr = self.sn_sync_sr_var.get()
        sr_dir = self.sn_sr_dir_var.get().strip() or None
        ed = self.sn_sync_eden_var.get()
        ed_romfs = self.sn_eden_romfs_var.get().strip() or None
        extra_raw = self.sn_extra_var.get().strip()
        def task():
            self.log(f"[*] Rendering ulang bgmname / playbgmname / bgmtitle -> {out_patch} ...")
            res = scenario_title_tool.build_bgm_titles(
                csv_path=csv_p,
                out_patch=out_patch,
                romfs_dir=romfs_p,
                sync_switchrecomp=sr,
                switchrecomp_dir=sr_dir,
                sync_eden=ed,
                eden_romfs_dir=ed_romfs,
                extra_dirs=extra_raw,
                log=self.log,
            )
            messagebox.showinfo("Sukses", f"Judul BGM Mode selesai dirender ({res['count']}/{res['total']} lagu)!\n\nPNG & SPM disimpan ke {len(res['targets'])} lokasi.")
        self.ui_thread(self.btn_sn_bld_bgm, "Rendering BGM PNG & SPM...", task)

    def run_sn_extract_sysnotif(self):
        csv_p = self.sn_sys_csv_var.get().strip()
        romfs_p = self.sn_romfs_var.get().strip() or None
        extra_raw = self.sn_extra_var.get().strip()
        def task():
            self.log(f"[*] Extract Notif Sistem (.binu8) -> {csv_p} ...")
            out = scenario_title_tool.extract_system_notifications_csv(csv_p, preserve_existing=True, romfs_dir=romfs_p, log=self.log)
            scenario_title_tool.mirror_plain_file(out, out.name, extra_raw, log=self.log)
            messagebox.showinfo("Sukses", f"Notifikasi error merah & info hijau diekspor ke:\n{out}")
        self.ui_thread(self.btn_sn_ext_sys, "Extracting notif sistem...", task)

    def run_sn_apply_sysnotif(self):
        csv_p = self.sn_sys_csv_var.get().strip()
        romfs_p = self.sn_romfs_var.get().strip() or None
        smod_p = self.sn_script_mod_var.get().strip() or None
        out_patch = self.sn_out_patch_var.get().strip() or str(Path(os.getcwd()) / "DC4FD_Indo_Patch")
        sr = self.sn_sync_sr_var.get()
        sr_dir = self.sn_sr_dir_var.get().strip() or None
        ed = self.sn_sync_eden_var.get()
        ed_romfs = self.sn_eden_romfs_var.get().strip() or None
        extra_raw = self.sn_extra_var.get().strip()
        def task():
            self.log(f"[*] Menerapkan Notif Sistem -> Script_Mod ({smod_p}) & {out_patch} ...")
            res = scenario_title_tool.apply_system_notifications_csv(
                csv_path=csv_p,
                out_patch=out_patch,
                romfs_dir=romfs_p,
                script_mod_dir=smod_p,
                sync_switchrecomp=sr,
                switchrecomp_dir=sr_dir,
                sync_eden=ed,
                eden_romfs_dir=ed_romfs,
                extra_dirs=extra_raw,
                log=self.log,
            )
            messagebox.showinfo("Sukses", f"Berhasil memperbarui {res['count']} file skrip sistem (.binu8)!")
        self.ui_thread(self.btn_sn_app_sys, "Applying notif sistem...", task)

    def run_sn_extract_exefs(self):
        dump_dir = self.sn_exefs_dump_var.get().strip()
        csv_p = self.sn_exefs_csv_var.get().strip()
        extra_raw = self.sn_extra_var.get().strip()
        def task():
            self.log(f"[*] Scan & Discover ExeFS dari {dump_dir} -> {csv_p} ...")
            n = exefs_patch_tool.discover_to_csv(dump_dir, csv_p, log=self.log)
            exefs_patch_tool.write_guide(str(Path(csv_p).parent))
            if Path(csv_p).is_file():
                scenario_title_tool.mirror_plain_file(Path(csv_p), Path(csv_p).name, extra_raw, log=self.log)
            messagebox.showinfo("Sukses", f"Scan ExeFS selesai (+{n} baris baru)!\nCSV siap diedit:\n{csv_p}")
        self.ui_thread(self.btn_sn_ext_exefs, "Scanning ExeFS...", task)

    def run_sn_apply_exefs(self):
        dump_dir = self.sn_exefs_dump_var.get().strip()
        csv_p = self.sn_exefs_csv_var.get().strip()
        out_dir = self.sn_exefs_out_var.get().strip() or str(Path(os.getcwd()) / "scratch" / "exefs_patch")
        sr = self.sn_sync_sr_var.get()
        sr_dir = self.sn_sr_dir_var.get().strip() or None
        ed = self.sn_sync_eden_var.get()
        ed_exefs = self.sn_eden_exefs_var.get().strip() or None
        extra_raw = self.sn_extra_var.get().strip()
        def task():
            self.log(f"[*] Menerapkan CSV ExeFS ({csv_p}) -> {out_dir} ...")
            res = exefs_patch_tool.patch_dump(dump_dir, csv_p, out_dir, log=self.log)
            if not res["ok"]:
                messagebox.showwarning("Gagal / Lewati", res["reason"] or "Tidak ada string yang diganti.")
                return
            copied = scenario_title_tool.sync_exefs_outputs(
                res["out"],
                sync_switchrecomp=sr,
                switchrecomp_dir=sr_dir,
                sync_eden=ed,
                eden_exefs_dir=ed_exefs,
                extra_dirs=extra_raw,
                log=self.log,
            )
            messagebox.showinfo("Sukses", f"ExeFS dipatch ({res['total']} penggantian) -> {res['out']}\nDisalin ke {len(copied)} lokasi tambahan.")
        self.ui_thread(self.btn_sn_app_exefs, "Applying ExeFS...", task)

    # ==================================================
    #  Tab 5: Build Patch Lengkap (build_full_patch.py)
    # ==================================================
    def setup_build_patch_tab(self):
        panel = ttk.Frame(self.tab_build, style="Panel.TFrame", padding=12)
        panel.pack(fill="both", expand=True, padx=4, pady=6)
        base_dir = Path(os.getcwd())

        # Baris 0-1: Folder Patch Output | Folder Script_Mod
        ttk.Label(panel, text="Folder Patch Output (default: DC4FD_Indo_Patch):").grid(row=0, column=0, sticky="w", pady=(0, 2))
        ttk.Label(panel, text="Folder Script Mod (.binu8 hasil Insert, default: romfs/Script_Mod):").grid(row=0, column=2, sticky="w", pady=(0, 2))

        self.bp_out_patch_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.bp_out_patch_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=1, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.bp_out_patch_var)).grid(row=1, column=1, sticky="w", padx=(0, 10), pady=(0, 6))

        self.bp_script_dir_var = tk.StringVar(value=str(base_dir / "romfs" / "Script_Mod"))
        tk.Entry(panel, textvariable=self.bp_script_dir_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=1, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.bp_script_dir_var)).grid(row=1, column=3, sticky="w", pady=(0, 6))

        # Pilihan komponen
        ttk.Label(panel, text="Komponen yang dibangun:").grid(row=2, column=0, columnspan=4, sticky="w", pady=(0, 2))
        comp_frame = tk.Frame(panel, bg="#282932")
        comp_frame.grid(row=3, column=0, columnspan=4, sticky="w", pady=(0, 6))
        self.bp_vars = {}
        for i, key in enumerate(build_full_patch.COMPONENTS):
            var = tk.BooleanVar(value=True)
            self.bp_vars[key] = var
            label = {
                "script": "Naskah Scenario (.binu8)",
                "ui-config": "UI Config (.datu8)",
                "ui-spm": "UI Layout (.spm)",
                "ui-png": "UI Tekstur (PNG)",
                "video": "Video Lirik OP (Movie/4fd_op.mp4)",
                "exefs": "Pesan Info ExeFS (dump milikmu)",
            }.get(key, key)
            tk.Checkbutton(comp_frame, text=label, variable=var, bg="#282932", fg="#f8f9fa", selectcolor="#1e1e24", activebackground="#282932", activeforeground="#ffffff").grid(row=i // 3, column=i % 3, sticky="w", padx=8, pady=1)

        # Baris 4-5: CSV Config | CSV SPM
        ttk.Label(panel, text="CSV Config terjemahan (default: scratch):").grid(row=4, column=0, sticky="w", pady=(0, 2))
        ttk.Label(panel, text="CSV SPM terjemahan (default: scratch):").grid(row=4, column=2, sticky="w", pady=(0, 2))

        self.bp_csv_config_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.bp_csv_config_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=5, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="CSV...", style="Browse.TButton", command=lambda: self.browse_files(self.bp_csv_config_var, [("CSV Files", "*.csv")])).grid(row=5, column=1, sticky="w", padx=(0, 10), pady=(0, 6))

        self.bp_csv_spm_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.bp_csv_spm_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=5, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="CSV...", style="Browse.TButton", command=lambda: self.browse_file(self.bp_csv_spm_var, [("CSV Files", "*.csv")])).grid(row=5, column=3, sticky="w", pady=(0, 6))

        # Baris 6-7: Folder PNG Hasil Edit | Video Lirik OP
        ttk.Label(panel, text="Folder PNG Hasil Edit (default: png_work/edited):").grid(row=6, column=0, sticky="w", pady=(0, 2))
        ttk.Label(panel, text="Video Lirik OP (kosong = auto-detect Movie/4fd_op.mp4):").grid(row=6, column=2, sticky="w", pady=(0, 2))

        self.bp_png_edited_var = tk.StringVar(value=str(base_dir / "png_work" / "edited"))
        tk.Entry(panel, textvariable=self.bp_png_edited_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=7, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.bp_png_edited_var)).grid(row=7, column=1, sticky="w", padx=(0, 10), pady=(0, 6))

        self.bp_video_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.bp_video_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=7, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="File...", style="Browse.TButton", command=lambda: self.browse_file(self.bp_video_var, [("MP4 Video", "*.mp4")])).grid(row=7, column=3, sticky="w", pady=(0, 6))

        # Baris 8-9: ExeFS file main / dump | ExeFS CSV pesan info
        ttk.Label(panel, text="ExeFS file main / dump (default: scratch/exefs_dump):").grid(row=8, column=0, sticky="w", pady=(0, 2))
        ttk.Label(panel, text="ExeFS CSV pesan info (default: scratch/exefs_messages.csv):").grid(row=8, column=2, sticky="w", pady=(0, 2))

        self.bp_exefs_main_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.bp_exefs_main_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=9, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        bp_ex_btn = tk.Frame(panel, bg="#282932")
        bp_ex_btn.grid(row=9, column=1, sticky="w", padx=(0, 10), pady=(0, 6))
        ttk.Button(bp_ex_btn, text="File", style="Browse.TButton", command=lambda: self.browse_file(self.bp_exefs_main_var, [("NSO main", "*"), ("Semua", "*.*")])).pack(side="left", padx=1)
        ttk.Button(bp_ex_btn, text="Dir", style="Browse.TButton", command=lambda: self.browse_folder(self.bp_exefs_main_var)).pack(side="left", padx=1)

        self.bp_exefs_csv_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.bp_exefs_csv_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=9, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="CSV...", style="Browse.TButton", command=lambda: self.browse_file(self.bp_exefs_csv_var, [("CSV Files", "*.csv")])).grid(row=9, column=3, sticky="w", pady=(0, 6))

        # Baris 10-13: ExeFS Output, Override Eden RomFS, & Salinan Ekstra
        ttk.Label(panel, text="ExeFS Output Folder main (default: scratch/exefs_patch):").grid(row=10, column=0, sticky="w", pady=(0, 2))
        ttk.Label(panel, text="Folder Pasang Emulator Kustom (--install, kosong = default Eden):").grid(row=10, column=2, sticky="w", pady=(0, 2))

        self.bp_exefs_out_var = tk.StringVar(value=str(base_dir / "scratch" / "exefs_patch"))
        tk.Entry(panel, textvariable=self.bp_exefs_out_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=11, column=0, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.bp_exefs_out_var)).grid(row=11, column=1, sticky="w", padx=(0, 10), pady=(0, 6))

        self.bp_eden_romfs_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.bp_eden_romfs_var, font=("Segoe UI", 9), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=11, column=2, sticky="ew", padx=(0, 4), pady=(0, 6))
        ttk.Button(panel, text="Folder...", style="Browse.TButton", command=lambda: self.browse_folder(self.bp_eden_romfs_var)).grid(row=11, column=3, sticky="w", pady=(0, 6))

        ttk.Label(panel, text="Folder Output Tambahan (Salin Ekstra romfs setelah Build, opsional, pisah ';'):").grid(row=12, column=0, columnspan=4, sticky="w", pady=(0, 2))
        self.bp_extra_out_var = tk.StringVar()
        tk.Entry(panel, textvariable=self.bp_extra_out_var, font=("Segoe UI", 8), bg="#1e1e24", fg="#ffffff", insertbackground="white", bd=1, relief="solid").grid(row=13, column=0, columnspan=3, sticky="ew", padx=(0, 4), pady=(0, 6))
        bp_ex_box = tk.Frame(panel, bg="#282932")
        bp_ex_box.grid(row=13, column=3, sticky="w", pady=(0, 6))
        ttk.Button(bp_ex_box, text="+", width=3, style="Browse.TButton", command=lambda: self.add_extra_dir(self.bp_extra_out_var)).pack(side="left", padx=1)
        ttk.Button(bp_ex_box, text="X", width=3, style="Browse.TButton", command=lambda: self.bp_extra_out_var.set("")).pack(side="left", padx=1)

        opt_frame = tk.Frame(panel, bg="#282932")
        opt_frame.grid(row=14, column=0, columnspan=4, sticky="w", pady=(0, 6))
        self.bp_zip_var = tk.BooleanVar(value=False)
        self.bp_install_var = tk.BooleanVar(value=False)
        tk.Checkbutton(opt_frame, text="Buat paket ZIP rilis (Atmosphere/Emulator/Ryujinx)", variable=self.bp_zip_var, bg="#282932", fg="#f8f9fa", selectcolor="#1e1e24", activebackground="#282932", activeforeground="#ffffff").pack(side="left", padx=(0, 14))
        tk.Checkbutton(opt_frame, text="Pasang otomatis ke emulator setelah build", variable=self.bp_install_var, bg="#282932", fg="#f8f9fa", selectcolor="#1e1e24", activebackground="#282932", activeforeground="#ffffff").pack(side="left")

        self.btn_build = ttk.Button(panel, text="Gas Build Patch Lengkap!", style="Primary.TButton", command=self.run_build_patch)
        self.btn_build.grid(row=15, column=0, columnspan=4, sticky="ew", pady=(2, 0))

        hint = ttk.Label(panel, text=(
            "Semua path memakai default & bisa diubah manual. Isi 'Folder Output Tambahan' bila ingin hasil romfs ikut disalin ke folder lain."))
        hint.grid(row=16, column=0, columnspan=4, sticky="w", pady=(4, 0))
        hint.configure(foreground="#adb5bd", font=("Segoe UI", 8))

        panel.columnconfigure(0, weight=1)
        panel.columnconfigure(2, weight=1)

    def run_build_patch(self):
        out_patch = self.bp_out_patch_var.get().strip()
        if not out_patch:
            messagebox.showerror("Error", "Tentukan folder patch output!")
            return
        only = [k for k, v in self.bp_vars.items() if v.get()]
        if not only:
            messagebox.showerror("Error", "Pilih minimal satu komponen!")
            return

        class Args: pass
        args = Args()
        args.out_patch = out_patch
        args.only = ",".join(only)
        args.script_dir = self.bp_script_dir_var.get().strip() or str(Path(os.getcwd()) / "romfs" / "Script_Mod")
        cfg_csvs = [p.strip() for p in self.bp_csv_config_var.get().split(";") if p.strip()]
        if not cfg_csvs:
            cfg_csvs = [str(Path(os.getcwd()) / "scratch" / "ui_strings_config.csv")]
        args.csv_config = cfg_csvs
        args.csv_spm = self.bp_csv_spm_var.get().strip() or str(Path(os.getcwd()) / "scratch" / "ui_strings_spm.csv")
        args.png_edited = self.bp_png_edited_var.get().strip() or str(Path(os.getcwd()) / "png_work" / "edited")
        args.video = self.bp_video_var.get().strip() or None
        args.zip = self.bp_zip_var.get()
        args.install = self.bp_install_var.get()
        main_sel = self.bp_exefs_main_var.get().strip()
        dump_dir = Path(os.getcwd()) / "scratch" / "exefs_dump"
        args.exefs_dump = main_sel if (main_sel and os.path.exists(main_sel)) else str(dump_dir)
        args.exefs_csv = self.bp_exefs_csv_var.get().strip() or str(Path(os.getcwd()) / "scratch" / "exefs_messages.csv")
        args.exefs_out = self.bp_exefs_out_var.get().strip() or str(Path(os.getcwd()) / "scratch" / "exefs_patch")
        args.eden_romfs_dir = self.bp_eden_romfs_var.get().strip()
        args.extra_out = self.bp_extra_out_var.get().strip()

        self.btn_build.config(state="disabled")
        self.status_var.set("Membangun patch lengkap...")

        def task():
            try:
                # Redirect print() dari builder ke log GUI
                import builtins
                orig_print = builtins.print
                def log_print(*a, **kw):
                    msg = " ".join(str(x) for x in a)
                    self.log(msg)
                builtins.print = log_print
                try:
                    rc = build_full_patch.build(args)
                finally:
                    builtins.print = orig_print
                if rc == 0:
                    self.status_var.set("Build patch selesai!")
                    messagebox.showinfo("Sukses", f"Patch lengkap selesai dibangun di:\n{out_patch}")
                else:
                    self.status_var.set("Build gagal.")
            except Exception as e:
                self.log(f"[!] Error: {e}")
                self.log(traceback.format_exc())
                self.status_var.set("Error saat build.")
                messagebox.showerror("Error", str(e))
            finally:
                self.btn_build.config(state="normal")

        threading.Thread(target=task, daemon=True).start()

    def browse_folder(self, target_var):
        path = filedialog.askdirectory()
        if path:
            target_var.set(os.path.normpath(path))

    def add_extra_dir(self, target_var):
        path = filedialog.askdirectory()
        if not path:
            return
        norm = os.path.normpath(path)
        curr = [p.strip() for p in target_var.get().split(";") if p.strip()]
        if all(os.path.normcase(os.path.abspath(p)) != os.path.normcase(os.path.abspath(norm)) for p in curr):
            curr.append(norm)
            target_var.set(";".join(curr))

    def _mirror_tree(self, src_root: Path, files_copied: list[Path], extra_raw: str):
        for d in scenario_title_tool.parse_extra_dirs(extra_raw):
            for f in files_copied:
                rel = f.relative_to(src_root)
                dst = d / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                import shutil
                shutil.copy2(f, dst)
            self.log(f"[Ekstra] -> {d} ({len(files_copied)} file)")

    def browse_files(self, target_var, filetypes):
        paths = filedialog.askopenfilenames(filetypes=filetypes)
        if paths:
            target_var.set(";".join(os.path.normpath(p) for p in paths))

    def browse_file(self, target_var, filetypes):
        path = filedialog.askopenfilename(filetypes=filetypes)
        if path:
            target_var.set(os.path.normpath(path))

    def log(self, text):
        self.log_text.insert("end", text + "\n")
        self.log_text.see("end")

    def clear_log(self):
        self.log_text.delete("1.0", "end")

    def run_extract(self):
        in_path = self.ext_in_var.get().strip()
        out_path = self.ext_out_var.get().strip()

        if not in_path or not os.path.exists(in_path):
            messagebox.showerror("Error", "Path input script (.binu8) tidak valid atau tidak ditemukan!")
            return
        if not out_path:
            messagebox.showerror("Error", "Tentukan path output JSON!")
            return

        self.btn_extract.config(state="disabled")
        self.status_var.set("Extracting script...")

        def task():
            try:
                p_in = Path(in_path)
                p_out = Path(out_path)

                if p_in.is_file():
                    self.log(f"[*] Extracting single file: {p_in.name}...")
                    if p_out.suffix.lower() != '.json':
                        p_out = p_out / (p_in.stem + '.json')
                    cnt = nexas_tool.extract_script(str(p_in), str(p_out))
                    scenario_title_tool.mirror_plain_file(p_out, p_out.name, self.ext_extra_var.get(), log=self.log)
                    self.log(f"[+] Selesai! Berhasil mengekstrak {cnt} baris ke: {p_out.name}")
                else:
                    files = [f for f in p_in.glob('**/*.binu8') if f.name != '__global.binu8']
                    self.log(f"[*] Menemukan {len(files)} file .binu8 di {p_in}...")
                    total_cnt = 0
                    written = []
                    for f in sorted(files):
                        rel = f.relative_to(p_in)
                        dst = p_out / rel.with_suffix('.json')
                        cnt = nexas_tool.extract_script(str(f), str(dst))
                        written.append(dst)
                        total_cnt += cnt
                        self.log(f"  - {f.name}: {cnt} dialog/monolog diekstrak")
                    self._mirror_tree(p_out, written, self.ext_extra_var.get())
                    self.log(f"[+] SELESAI! Total {len(files)} file ({total_cnt} dialog/monolog) tersimpan di:\n    {p_out}")

                self.status_var.set("Extract selesai!")
                messagebox.showinfo("Sukses", "Ekstraksi script selesai dengan sukses!")
            except Exception as e:
                self.log(f"[!] Error saat ekstraksi: {e}")
                self.status_var.set("Error saat ekstraksi.")
                messagebox.showerror("Error", f"Terjadi kesalahan: {e}")
            finally:
                self.btn_extract.config(state="normal")

        threading.Thread(target=task, daemon=True).start()

    def run_insert(self):
        base_path = self.ins_base_var.get().strip()
        json_path = self.ins_json_var.get().strip()
        out_path = self.ins_out_var.get().strip()
        wrap_val = self.ins_wrap_var.get()

        if not base_path or not os.path.exists(base_path):
            messagebox.showerror("Error", "Path base (.binu8 asli) tidak ditemukan!")
            return
        if not json_path or not os.path.exists(json_path):
            messagebox.showerror("Error", "Path JSON terjemahan tidak ditemukan!")
            return
        if not out_path:
            messagebox.showerror("Error", "Tentukan path folder output mod!")
            return

        self.btn_insert.config(state="disabled")
        self.status_var.set("Inserting translated script...")

        def task():
            try:
                b_p = Path(base_path)
                j_p = Path(json_path)
                o_p = Path(out_path)

                if b_p.is_file() and j_p.is_file():
                    self.log(f"[*] Rebuilding single file: {b_p.name} (WordWrap={wrap_val})...")
                    if o_p.suffix.lower() != '.binu8':
                        o_p = o_p / b_p.name
                    cnt = nexas_tool.insert_script(str(b_p), str(j_p), str(o_p), word_wrap=wrap_val)
                    scenario_title_tool.mirror_plain_file(o_p, o_p.name, self.ins_extra_var.get(), log=self.log)
                    self.log(f"[+] Selesai! {cnt} baris terjemahan berhasil diinjeksi ke: {o_p.name}")
                else:
                    json_files = list(j_p.glob('**/*.json'))
                    self.log(f"[*] Menemukan {len(json_files)} file JSON di {j_p} (WordWrap={wrap_val})...")
                    inserted_cnt = 0
                    written = []
                    for jf in sorted(json_files):
                        rel = jf.relative_to(j_p)
                        bin_orig = b_p / rel.with_suffix('.binu8')
                        if not bin_orig.exists():
                            self.log(f"  [Skip] Base binu8 tidak ditemukan untuk: {jf.name}")
                            continue
                        bin_out = o_p / rel.with_suffix('.binu8')
                        cnt = nexas_tool.insert_script(str(bin_orig), str(jf), str(bin_out), word_wrap=wrap_val)
                        written.append(bin_out)
                        inserted_cnt += 1
                        self.log(f"  - Injected {jf.name} -> {bin_out.name} ({cnt} baris)")
                    self._mirror_tree(o_p, written, self.ins_extra_var.get())
                    self.log(f"[+] SELESAI! Berhasil merekonstruksi {inserted_cnt} file .binu8 ke:\n    {o_p}")

                # Copy custom system.datu8 to mod Config if available
                custom_cfg = Path(os.getcwd()) / "romfs" / "Custom Config" / "system.datu8"
                if custom_cfg.exists():
                    target_cfg_dir = o_p.parent / "Config"
                    target_cfg_dir.mkdir(parents=True, exist_ok=True)
                    import shutil
                    shutil.copy2(str(custom_cfg), str(target_cfg_dir / "system.datu8"))
                    self.log(f"[+] Otomatis menyertakan file font Custom Config:\n    -> {target_cfg_dir / 'system.datu8'}")

                self.status_var.set("Insert selesai!")
                messagebox.showinfo("Sukses", "Injeksi script selesai dengan sukses!")
            except Exception as e:
                self.log(f"[!] Error saat insert: {e}")
                self.status_var.set("Error saat insert.")
                messagebox.showerror("Error", f"Terjadi kesalahan: {e}")
            finally:
                self.btn_insert.config(state="normal")

        threading.Thread(target=task, daemon=True).start()

if __name__ == "__main__":
    app = NeXASGUI()
    app.mainloop()
