#!/usr/bin/env python3
"""
GHOSTSCRIPT STUDIO — PREMIUM NATIVE DESKTOP GUI
Created by: Antigravity (Advanced Agentic Coding Team, Google DeepMind)

Requires standard Python 3.x and Tkinter. Zero external dependencies.
Works natively on Windows, macOS, and Linux.
"""

import os
import sys
import platform
import shutil
import subprocess
import threading
import queue
import json
import hashlib
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

# --- Constants & Config ---
CONFIG_FILE = os.path.join(os.path.expanduser('~'), '.gs_gui_config.json')

class GhostscriptGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Ghostscript Studio — Native GUI")
        self.root.geometry("1200x890")
        self.root.minimum_size = (1000, 750)
        
        # Determine Platform & Default binary
        self.os_type = platform.system()
        self.gs_binary = self.detect_default_gs_binary()
        
        # Load user configurations (saved overrides)
        self.load_config()
        
        # Execution & Interactive State Variables
        self.process_queue = queue.Queue()
        self.execution_active = False
        self.active_process = None
        self.uploaded_files = [] # Holds absolute file paths
        
        # Premium GUI Interactive State Variables
        self.current_preview_page = 1
        self.total_preview_pages = 1
        self.temp_preview_files = [] # Track generated preview files to delete on exit
        self.custom_output_path = "" # Custom user output path selection
        self.current_photo_image = None
        
        # Initialize UI Style engine
        self.setup_styles()
        
        # Create Main layout widgets
        self.create_widgets()
        
        # Bind events & Hotkeys
        self.bind_events()
        
        # Initial status reporting
        self.log_message("system", f"Ghostscript GUI Initialized on {self.os_type}.")
        self.check_binary_availability()
        self.update_command_preview()
        
        # Reset preview state
        self.draw_preview_no_file()

    # --- Style & Aesthetic System ---
    def setup_styles(self):
        self.style = ttk.Style()
        
        # Use Clam theme as a baseline for cross-platform customizations
        if 'clam' in self.style.theme_names():
            self.style.theme_use('clam')
            
        # Obsidian Dark Color Palette (Zinc/Slate Series)
        self.colors = {
            'bg_main': '#0f0f12',     # Main dark background
            'bg_card': '#18181f',     # Card/container background
            'bg_input': '#09090b',    # Text area / Input background
            'fg_white': '#f4f4f5',    # Crisp off-white text
            'fg_slate': '#a1a1aa',    # Slate gray
            'fg_muted': '#52525b',    # Muted dark gray
            'accent_blue': '#3b82f6', # Electric Blue
            'accent_cyan': '#06b6d4', # Neon Cyan
            'accent_indigo': '#6366f1', # Vibrant Indigo
            'success': '#10b981',     # Emerald Green
            'warning': '#f59e0b',     # Amber Orange
            'error': '#ef4444'        # Vibrant Crimson Red
        }

        # Apply basic frame configurations
        self.root.configure(bg=self.colors['bg_main'])
        
        self.style.configure('.',
            background=self.colors['bg_main'],
            foreground=self.colors['fg_white'],
            fieldbackground=self.colors['bg_input'],
            troughcolor=self.colors['bg_input'],
            font=('Segoe UI' if self.os_type == 'Windows' else 'Helvetica', 10)
        )
        
        # Card frames layout styling
        self.style.configure('Card.TFrame', background=self.colors['bg_card'], relief='flat')
        self.style.configure('Dark.TFrame', background=self.colors['bg_main'], relief='flat')
        
        # Labels
        self.style.configure('TLabel', background=self.colors['bg_card'], foreground=self.colors['fg_white'])
        self.style.configure('Header.TLabel', background=self.colors['bg_card'], foreground=self.colors['accent_blue'], font=('Segoe UI' if self.os_type == 'Windows' else 'Helvetica', 11, 'bold'))
        self.style.configure('Title.TLabel', background=self.colors['bg_main'], foreground=self.colors['fg_white'], font=('Segoe UI' if self.os_type == 'Windows' else 'Helvetica', 16, 'bold'))
        
        # Combobox / Entry dropdowns
        self.style.configure('TCombobox', selectbackground=self.colors['accent_blue'], selectforeground=self.colors['bg_main'])
        self.style.map('TCombobox', fieldbackground=[('readonly', self.colors['bg_input'])], foreground=[('readonly', self.colors['fg_white'])])
        
        self.style.configure('TEntry', insertcolor=self.colors['fg_white'])
        
        # Checkboxes
        self.style.configure('TCheckbutton', background=self.colors['bg_card'], foreground=self.colors['fg_white'])
        self.style.map('TCheckbutton', 
            background=[('active', self.colors['bg_card'])],
            foreground=[('active', self.colors['accent_cyan'])]
        )

        # Tab Notebook controls
        self.style.configure('TNotebook', background=self.colors['bg_card'], borderwidth=1, relief='flat')
        self.style.configure('TNotebook.Tab', 
            background=self.colors['bg_main'], 
            foreground=self.colors['fg_slate'],
            padding=[12, 6], 
            borderwidth=0
        )
        self.style.map('TNotebook.Tab', 
            background=[('selected', self.colors['bg_card'])], 
            foreground=[('selected', self.colors['accent_cyan'])],
            font=[('selected', ('Segoe UI' if self.os_type == 'Windows' else 'Helvetica', 10, 'bold'))]
        )

        # Button Styling
        self.style.configure('TButton', background=self.colors['bg_main'], foreground=self.colors['fg_white'], borderwidth=1, focuscolor=self.colors['accent_blue'])
        self.style.map('TButton',
            background=[('active', self.colors['bg_card']), ('disabled', self.colors['bg_main'])],
            foreground=[('active', self.colors['accent_blue']), ('disabled', self.colors['fg_muted'])]
        )

        self.style.configure('Primary.TButton', background=self.colors['accent_blue'], foreground=self.colors['bg_main'], font=('Segoe UI' if self.os_type == 'Windows' else 'Helvetica', 10, 'bold'))
        self.style.map('Primary.TButton',
            background=[('active', '#1d4ed8'), ('disabled', self.colors['fg_muted'])],
            foreground=[('active', self.colors['fg_white']), ('disabled', self.colors['bg_main'])]
        )

        self.style.configure('Secondary.TButton', background=self.colors['success'], foreground=self.colors['bg_main'], font=('Segoe UI' if self.os_type == 'Windows' else 'Helvetica', 10, 'bold'))
        self.style.map('Secondary.TButton',
            background=[('active', '#047857')],
            foreground=[('active', self.colors['fg_white'])]
        )

        # Custom Scrollbar styling
        self.style.configure('Vertical.TScrollbar', background=self.colors['bg_card'], troughcolor=self.colors['bg_input'], borderwidth=0, arrowsize=10)
        self.style.map('Vertical.TScrollbar',
            background=[('active', self.colors['accent_blue']), ('pressed', self.colors['accent_indigo'])]
        )

    # --- Widget Construction ---
    def create_widgets(self):
        # Master grid config
        self.root.rowconfigure(1, weight=1)
        self.root.columnconfigure(0, weight=1)
        
        # 1. Header Area
        header_frame = ttk.Frame(self.root, style='Dark.TFrame', padding=10)
        header_frame.grid(row=0, column=0, sticky='ew')
        header_frame.columnconfigure(1, weight=1)
        
        title_lbl = ttk.Label(header_frame, text="GHOSTSCRIPT STUDIO", style='Title.TLabel')
        title_lbl.grid(row=0, column=0, sticky='w')
        
        subtitle_lbl = ttk.Label(header_frame, text="Native Cross-Platform Action Dashboard & PDF IDE", background=self.colors['bg_main'], foreground=self.colors['fg_slate'], font=('Helvetica', 9))
        subtitle_lbl.grid(row=1, column=0, sticky='w')
        
        # Global status badge
        self.status_badge_val = tk.StringVar(value="● Checking Binary...")
        self.status_lbl = tk.Label(header_frame, textvariable=self.status_badge_val, bg=self.colors['bg_input'], fg=self.colors['warning'], font=('Helvetica', 9, 'bold'), padx=12, pady=4, relief='flat', bd=0)
        self.status_lbl.grid(row=0, column=2, rowspan=2, sticky='e', padx=10)

        # 2. Main Workspace layout (Three columns)
        workspace_frame = ttk.Frame(self.root, style='Dark.TFrame', padding=10)
        workspace_frame.grid(row=1, column=0, sticky='nsew')
        workspace_frame.rowconfigure(0, weight=1)
        workspace_frame.columnconfigure(0, weight=1) # Left Sidebar
        workspace_frame.columnconfigure(1, weight=2) # Center Options
        workspace_frame.columnconfigure(2, weight=1) # Right Preview

        # ==========================================
        # COLUMN 0: Left Sidebar (File List & Presets)
        # ==========================================
        col0_frame = ttk.Frame(workspace_frame, style='Dark.TFrame', padding=5)
        col0_frame.grid(row=0, column=0, sticky='nsew')
        col0_frame.rowconfigure(1, weight=1)
        col0_frame.columnconfigure(0, weight=1)

        # File List Card
        files_card = ttk.Frame(col0_frame, style='Card.TFrame', padding=12)
        files_card.grid(row=0, column=0, sticky='nsew', pady=(0, 10))
        files_card.columnconfigure(0, weight=1)
        files_card.rowconfigure(1, weight=1)

        files_hdr = ttk.Label(files_card, text="1. Input Documents", style='Header.TLabel')
        files_hdr.grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 8))

        # File list queue
        self.file_listbox = tk.Listbox(files_card, bg=self.colors['bg_input'], fg=self.colors['fg_white'],
                                       selectbackground=self.colors['accent_blue'], selectforeground=self.colors['fg_white'],
                                       borderwidth=1, highlightthickness=0, selectmode='single', font=('Helvetica', 9), cursor="hand2")
        self.file_listbox.grid(row=1, column=0, sticky='nsew', pady=(0, 6))
        self.bind_desc(self.file_listbox, "Source Queue: Displays loaded files. Click a file to render its page in the visual preview.")

        # Scrollbar
        files_scroll = ttk.Scrollbar(files_card, orient="vertical", command=self.file_listbox.yview, style='Vertical.TScrollbar')
        files_scroll.grid(row=1, column=1, sticky='ns', pady=(0, 6))
        self.file_listbox.config(yscrollcommand=files_scroll.set)

        # Files controls
        files_actions = ttk.Frame(files_card, style='Card.TFrame')
        files_actions.grid(row=2, column=0, columnspan=2, sticky='ew')
        files_actions.columnconfigure((0,1,2,3), weight=1)

        add_btn = ttk.Button(files_actions, text="Add File(s)", command=self.add_files_dialog, cursor="hand2")
        add_btn.grid(row=0, column=0, padx=2)
        self.bind_desc(add_btn, "Add File(s): Opens file explorer (Ctrl+O) to append documents into the queue.")
        
        rem_btn = ttk.Button(files_actions, text="Remove", command=self.remove_selected_file, cursor="hand2")
        rem_btn.grid(row=0, column=1, padx=2)
        self.bind_desc(rem_btn, "Remove: Deletes the currently selected document from your file queue.")

        up_btn = ttk.Button(files_actions, text="▲ Up", command=self.move_file_up, cursor="hand2")
        up_btn.grid(row=0, column=2, padx=2)
        self.bind_desc(up_btn, "Up: Moves the selected document higher up in sequence for merging/compiling.")

        dn_btn = ttk.Button(files_actions, text="▼ Down", command=self.move_file_down, cursor="hand2")
        dn_btn.grid(row=0, column=3, padx=2)
        self.bind_desc(dn_btn, "Down: Moves the selected document lower down in sequence.")

        # Presets Card
        presets_card = ttk.Frame(col0_frame, style='Card.TFrame', padding=12)
        presets_card.grid(row=1, column=0, sticky='nsew')
        presets_card.columnconfigure(0, weight=1)

        presets_hdr = ttk.Label(presets_card, text="Quick Command Presets", style='Header.TLabel')
        presets_hdr.grid(row=0, column=0, sticky='w', pady=(0, 10))

        preset_btns = [
            ("⚡ Compress for Web (/screen)", lambda: self.load_preset_profile("compress_web"), "Preset - Compress for Web: Optimizes PDF structure and downsamples images to 72 DPI (/screen)."),
            ("🖼️ Render Pages to PNG (150 DPI)", lambda: self.load_preset_profile("render_png"), "Preset - Render PNG: Converts PDF pages into high-fidelity 150 DPI PNG raster images."),
            ("📚 Merge Documents (Multiple PDFs)", lambda: self.load_preset_profile("merge_pdfs"), "Preset - Merge PDFs: Chains multiple files together to create a single output document."),
            ("✂️ Page Extractor (Select Pages)", lambda: self.load_preset_profile("extract_pages"), "Preset - Extract Pages: Extracts a specific subset page range from the loaded document."),
            ("🔘 Force Monochrome Grayscale", lambda: self.load_preset_profile("grayscale"), "Preset - Force Monochrome: Converts color channels to 8-bit gray process-models."),
            ("📝 Extract Plain text (.txt)", lambda: self.load_preset_profile("extract_text"), "Preset - Extract Text: Parses plain-text characters out of document layers to a .txt file."),
            ("🔒 Apply User/Owner Password", lambda: self.load_preset_profile("secure_pdf"), "Preset - Apply Security: Restricts printing/copying and sets RC4 owner/user password locks.")
        ]

        for i, (name, fn, desc) in enumerate(preset_btns):
            btn = ttk.Button(presets_card, text=name, command=fn, cursor="hand2")
            btn.grid(row=i+1, column=0, sticky='ew', pady=4)
            self.bind_desc(btn, desc)

        # ==========================================
        # COLUMN 1: Central Config Board (Tabs)
        # ==========================================
        col1_frame = ttk.Frame(workspace_frame, style='Dark.TFrame', padding=5)
        col1_frame.grid(row=0, column=1, sticky='nsew', padx=10)
        col1_frame.rowconfigure(0, weight=1)
        col1_frame.columnconfigure(0, weight=1)

        config_card = ttk.Frame(col1_frame, style='Card.TFrame', padding=12)
        config_card.grid(row=0, column=0, sticky='nsew')
        config_card.rowconfigure(1, weight=1)
        config_card.columnconfigure(0, weight=1)

        config_hdr = ttk.Label(config_card, text="2. Parameters Configurator", style='Header.TLabel')
        config_hdr.grid(row=0, column=0, sticky='w', pady=(0, 10))

        # Notebook tabs panel
        self.notebook = ttk.Notebook(config_card)
        self.notebook.grid(row=1, column=0, sticky='nsew')

        # Tab Frames
        self.tab_render = ttk.Frame(self.notebook, style='Card.TFrame', padding=15)
        self.tab_compress = ttk.Frame(self.notebook, style='Card.TFrame', padding=15)
        self.tab_pages = ttk.Frame(self.notebook, style='Card.TFrame', padding=15)
        self.tab_colors = ttk.Frame(self.notebook, style='Card.TFrame', padding=15)
        self.tab_scale = ttk.Frame(self.notebook, style='Card.TFrame', padding=15)
        self.tab_security = ttk.Frame(self.notebook, style='Card.TFrame', padding=15)
        self.tab_switches = ttk.Frame(self.notebook, style='Card.TFrame', padding=15)

        self.notebook.add(self.tab_render, text="Format & Render")
        self.notebook.add(self.tab_compress, text="Compression")
        self.notebook.add(self.tab_pages, text="Page Range")
        self.notebook.add(self.tab_colors, text="Colors")
        self.notebook.add(self.tab_scale, text="Scale & Size")
        self.notebook.add(self.tab_security, text="Security")
        self.notebook.add(self.tab_switches, text="Switches")

        self.build_tab_render()
        self.build_tab_compress()
        self.build_tab_pages()
        self.build_tab_colors()
        self.build_tab_scale()
        self.build_tab_security()
        self.build_tab_switches()

        # ==========================================
        # COLUMN 2: Right Sidebar (Previews & Exec)
        # ==========================================
        col2_frame = ttk.Frame(workspace_frame, style='Dark.TFrame', padding=5)
        col2_frame.grid(row=0, column=2, sticky='nsew')
        col2_frame.rowconfigure(0, weight=1)
        col2_frame.columnconfigure(0, weight=1)

        col2_wrapper = ttk.Frame(col2_frame, style='Dark.TFrame')
        col2_wrapper.grid(row=0, column=0, sticky='nsew')
        col2_wrapper.columnconfigure(0, weight=1)
        col2_wrapper.rowconfigure(0, weight=0) # Settings
        col2_wrapper.rowconfigure(1, weight=0) # Live Cmd Preview
        col2_wrapper.rowconfigure(2, weight=1) # Visual Page Previewer (Stretches)

        # Settings Override Card
        settings_card = ttk.Frame(col2_wrapper, style='Card.TFrame', padding=12)
        settings_card.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        settings_card.columnconfigure(1, weight=1)

        set_hdr = ttk.Label(settings_card, text="⚙️ Studio Settings", style='Header.TLabel')
        set_hdr.grid(row=0, column=0, columnspan=3, sticky='w', pady=(0, 8))

        binary_lbl = ttk.Label(settings_card, text="GS Binary path:")
        binary_lbl.grid(row=1, column=0, sticky='w')

        self.binary_path_var = tk.StringVar(value=self.gs_binary)
        binary_entry = ttk.Entry(settings_card, textvariable=self.binary_path_var, font=('Helvetica', 9))
        binary_entry.grid(row=1, column=1, sticky='ew', padx=6)
        self.bind_desc(binary_entry, "GS Binary Path: Specifies the location of your local Ghostscript executable (loaded persistently).")

        browse_bin_btn = ttk.Button(settings_card, text="...", width=3, command=self.browse_binary_override, cursor="hand2")
        browse_bin_btn.grid(row=1, column=2, sticky='e')
        self.bind_desc(browse_bin_btn, "Browse Binary: Opens file browser to override and select your custom local Ghostscript binary.")

        # Command Preview Card
        cmd_card = ttk.Frame(col2_wrapper, style='Card.TFrame', padding=12)
        cmd_card.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        cmd_card.rowconfigure(1, weight=1)
        cmd_card.columnconfigure(0, weight=1)

        cmd_hdr = ttk.Label(cmd_card, text="Live Command Preview (Clickable)", style='Header.TLabel')
        cmd_hdr.grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 6))

        # Formatted read-only Text box
        self.cmd_text = tk.Text(cmd_card, bg=self.colors['bg_input'], fg='#e2e8f0', font=('Consolas' if self.os_type == 'Windows' else 'Courier', 10), borderwidth=1, relief='solid', height=7, wrap='char')
        self.cmd_text.grid(row=1, column=0, sticky='nsew', pady=(0, 8))
        self.cmd_text.config(state='disabled')
        self.bind_desc(self.cmd_text, "Command Preview: Live compiled command. Click highlighted flags to navigate instantly to their options tab.")

        cmd_scroll = ttk.Scrollbar(cmd_card, orient="vertical", command=self.cmd_text.yview, style='Vertical.TScrollbar')
        cmd_scroll.grid(row=1, column=1, sticky='ns', pady=(0, 8))
        self.cmd_text.config(yscrollcommand=cmd_scroll.set)

        copy_btn = ttk.Button(cmd_card, text="📋 Copy Command", command=self.copy_command_clipboard, cursor="hand2")
        copy_btn.grid(row=2, column=0, sticky='w', padx=2)
        self.bind_desc(copy_btn, "Copy Command: Copies the highlighted Ghostscript terminal syntax to your clipboard.")

        self.exec_btn = ttk.Button(cmd_card, text="⚡ Run Action", style='Primary.TButton', command=self.execute_action, cursor="hand2")
        self.exec_btn.grid(row=2, column=1, sticky='e', padx=2)
        self.bind_desc(self.exec_btn, "Run Action: Starts the Ghostscript compilation process asynchronously (Ctrl+R).")

        # Document Page Previewer Card (COLUMN 2, ROW 2 - Occupies stretching space)
        self.preview_card = ttk.Frame(col2_wrapper, style='Card.TFrame', padding=12)
        self.preview_card.grid(row=2, column=0, sticky='nsew')
        self.preview_card.columnconfigure(0, weight=1)
        self.preview_card.rowconfigure(1, weight=1)

        preview_hdr = ttk.Label(self.preview_card, text="📄 Document Visual Preview", style='Header.TLabel')
        preview_hdr.grid(row=0, column=0, sticky='w', pady=(0, 6))

        # Sleek vector thumbnail canvas
        self.preview_canvas = tk.Canvas(self.preview_card, bg='#09090b', highlightthickness=1, highlightbackground='#27272a', width=180, height=240, cursor="hand2")
        self.preview_canvas.grid(row=1, column=0, sticky='nsew', pady=(0, 6))
        self.bind_desc(self.preview_canvas, "Visual Page Previewer: Live rendered vector snapshot. Click canvas to force reload preview page.")

        # Navigation controls
        nav_frame = ttk.Frame(self.preview_card, style='Card.TFrame')
        nav_frame.grid(row=2, column=0, sticky='ew')
        nav_frame.columnconfigure((0, 2), weight=0)
        nav_frame.columnconfigure(1, weight=1)

        self.prev_page_btn = ttk.Button(nav_frame, text="◀", width=3, command=self.load_prev_preview_page, cursor="hand2")
        self.prev_page_btn.grid(row=0, column=0, padx=2)
        self.bind_desc(self.prev_page_btn, "Previous Page: Flips to the previous document page preview.")

        self.page_num_lbl = ttk.Label(nav_frame, text="Page 0 of 0", anchor='center', foreground=self.colors['accent_cyan'], font=('Helvetica', 9, 'bold'))
        self.page_num_lbl.grid(row=0, column=1, sticky='ew')

        self.next_page_btn = ttk.Button(nav_frame, text="▶", width=3, command=self.load_next_preview_page, cursor="hand2")
        self.next_page_btn.grid(row=0, column=2, padx=2)
        self.bind_desc(self.next_page_btn, "Next Page: Flips to the next document page preview.")

        # 3. Bottom Terminal Panel
        term_frame = ttk.Frame(self.root, style='Dark.TFrame', padding=(0, 10, 0, 0))
        term_frame.grid(row=2, column=0, sticky='ew')
        term_frame.columnconfigure(0, weight=1)
        term_frame.rowconfigure(1, weight=1)

        term_header = ttk.Frame(term_frame, style='Card.TFrame', padding=(16, 8))
        term_header.grid(row=0, column=0, sticky='ew')
        term_header.columnconfigure(1, weight=1)

        term_title = ttk.Label(term_header, text="💻 INTERACTIVE EMBEDDED CONSOLE LOGS", style='Header.TLabel')
        term_title.grid(row=0, column=0, sticky='w')

        clear_term_btn = ttk.Button(term_header, text="Clear Console", command=self.clear_console, cursor="hand2")
        clear_term_btn.grid(row=0, column=2, sticky='e')
        self.bind_desc(clear_term_btn, "Clear Console: Wipes clean the visual terminal console logs window (Ctrl+L).")

        self.term_logs = tk.Text(term_frame, bg='#060810', fg='#e2e8f0', font=('Consolas' if self.os_type == 'Windows' else 'Courier', 9), borderwidth=1, relief='solid', height=7, wrap='char')
        self.term_logs.grid(row=1, column=0, sticky='nsew')
        self.bind_desc(self.term_logs, "Embedded Terminal Logs: Displays live compilation stdout/stderr streams line-by-line in real-time.")
        
        term_scroll = ttk.Scrollbar(term_frame, orient="vertical", command=self.term_logs.yview, style='Vertical.TScrollbar')
        term_scroll.grid(row=1, column=1, sticky='ns')
        self.term_logs.config(yscrollcommand=term_scroll.set)

        # Color code formatting tags
        self.term_logs.tag_configure('system', foreground=self.colors['accent_cyan'])
        self.term_logs.tag_configure('prompt', foreground=self.colors['warning'])
        self.term_logs.tag_configure('stdout', foreground='#cbd5e1')
        self.term_logs.tag_configure('success', foreground=self.colors['success'])
        self.term_logs.tag_configure('error', foreground=self.colors['error'])

        # 4. Description Helper Bar at the very bottom
        self.desc_var = tk.StringVar(value="Hover over any option to see a detailed explanation of its Ghostscript function.")
        desc_bar = tk.Label(self.root, textvariable=self.desc_var, bg=self.colors['bg_card'], fg=self.colors['fg_slate'], font=('Helvetica', 9, 'italic'), anchor='w', padx=15, pady=8, relief='flat')
        desc_bar.grid(row=3, column=0, sticky='ew', pady=(5, 0))

        # Setup IDE clickable links triggers in syntax previewer
        self.setup_highlight_binds()

    # --- Notebook Options Tabs Builders ---

    def build_tab_render(self):
        self.tab_render.columnconfigure(1, weight=1)
        
        # Operation Selector
        ttk.Label(self.tab_render, text="Primary Action:").grid(row=0, column=0, sticky='w', pady=8)
        self.action_var = tk.StringVar(value="compress")
        self.action_combo = ttk.Combobox(self.tab_render, textvariable=self.action_var, state="readonly")
        self.action_combo['values'] = (
            "Compress/Optimize PDF",
            "Render PDF to Image Pages",
            "Merge Multiple PDFs",
            "Extract Page Range",
            "Split PDF to Single Pages",
            "Convert PDF to Grayscale",
            "Extract Text Content",
            "Convert PostScript (PS/EPS) to PDF",
            "Convert PDF to PostScript (PS)",
            "Encrypt PDF Document",
            "Resize / Re-scale PDF Canvas"
        )
        self.action_combo.grid(row=0, column=1, sticky='ew', pady=8)
        self.bind_desc(self.action_combo, "Primary Action: Selects the device output profile (e.g. compress, convert to image, merge, extract).")

        # Custom Output Destination Selector (PREMIUM)
        ttk.Label(self.tab_render, text="Output Save Location:").grid(row=1, column=0, sticky='w', pady=8)
        self.output_dest_frame = ttk.Frame(self.tab_render, style='Card.TFrame')
        self.output_dest_frame.grid(row=1, column=1, sticky='ew', pady=8)
        self.output_dest_frame.columnconfigure(0, weight=1)
        
        self.output_path_var = tk.StringVar(value="[Auto Generated]")
        self.output_entry = ttk.Entry(self.output_dest_frame, textvariable=self.output_path_var, font=('Helvetica', 9))
        self.output_entry.grid(row=0, column=0, sticky='ew', padx=(0, 6))
        self.bind_desc(self.output_entry, "Output Destination: Shows target save location. Click 'Save As...' to override manually.")
        
        self.output_browse_btn = ttk.Button(self.output_dest_frame, text="Save As...", command=self.browse_custom_output, cursor="hand2")
        self.output_browse_btn.grid(row=0, column=1, sticky='e')
        self.bind_desc(self.output_browse_btn, "Save As...: Opens native OS save dialog to specify custom name and output folder.")

        # Image Devices (Conditional display)
        self.device_lbl = ttk.Label(self.tab_render, text="Image Format (Device):")
        self.device_var = tk.StringVar(value="png16m")
        self.device_combo = ttk.Combobox(self.tab_render, textvariable=self.device_var, state="readonly")
        self.device_combo['values'] = (
            "PNG - 24-bit RGB (Color) [png16m]",
            "PNG - 32-bit RGBA (Transparent) [pngalpha]",
            "PNG - 8-bit Grayscale [pnggray]",
            "PNG - 1-bit Monochrome [pngmono]",
            "JPEG - Color [jpeg]",
            "JPEG - Grayscale [jpeggray]",
            "TIFF - 24-bit Color [tiff24nc]",
            "TIFF - G4 B&W Compressed [tiffg4]"
        )
        self.bind_desc(self.device_combo, "Image Format (Device): Mapped to -sDEVICE options for rendering pages as image frames.")

        # Resolution slider
        self.res_lbl = ttk.Label(self.tab_render, text="Output Resolution:")
        self.res_scale_frame = ttk.Frame(self.tab_render, style='Card.TFrame')
        self.res_var = tk.DoubleVar(value=150.0)
        self.res_scale = ttk.Scale(self.res_scale_frame, from_=72, to=600, variable=self.res_var, command=self.update_res_lbl)
        self.res_scale.grid(row=0, column=0, sticky='ew')
        self.res_scale_frame.columnconfigure(0, weight=1)
        self.res_val_lbl = ttk.Label(self.res_scale_frame, text="150 DPI", foreground=self.colors['accent_cyan'], width=10)
        self.res_val_lbl.grid(row=0, column=1, padx=10)
        self.bind_desc(self.res_scale, "Output Resolution: Adjusts the output rendering DPI (dots per inch) for images (mapped to -r).")

    def update_res_lbl(self, val):
        dpi = int(float(val))
        self.res_val_lbl.config(text=f"{dpi} DPI")
        self.update_command_preview()

    def build_tab_compress(self):
        self.tab_compress.columnconfigure(1, weight=1)
        
        # PDFSettings Select
        ttk.Label(self.tab_compress, text="Compression Preset:").grid(row=0, column=0, sticky='w', pady=8)
        self.pdfsettings_var = tk.StringVar(value="Default")
        self.pdfsettings_combo = ttk.Combobox(self.tab_compress, textvariable=self.pdfsettings_var, state="readonly")
        self.pdfsettings_combo['values'] = (
            "Default (Standard Quality)",
            "Screen (Smallest, web 72 DPI)",
            "Ebook (Medium quality 150 DPI)",
            "Printer (High quality 300 DPI)",
            "Prepress (Highest print quality 300 DPI)"
        )
        self.pdfsettings_combo.grid(row=0, column=1, sticky='ew', pady=8)
        self.bind_desc(self.pdfsettings_combo, "PDF Settings Preset: Pre-configures image downsampling, compressions, and page quality levels.")

        # PDF Compatibility Level
        ttk.Label(self.tab_compress, text="Compatibility Version:").grid(row=1, column=0, sticky='w', pady=8)
        self.comp_var = tk.StringVar(value="PDF 1.4")
        self.comp_combo = ttk.Combobox(self.tab_compress, textvariable=self.comp_var, state="readonly")
        self.comp_combo['values'] = ("PDF 1.3", "PDF 1.4", "PDF 1.5", "PDF 1.6", "PDF 1.7")
        self.comp_combo.grid(row=1, column=1, sticky='ew', pady=8)
        self.bind_desc(self.comp_combo, "Compatibility Version: Sets the target PDF specification version (mapped to -dCompatibilityLevel).")

    def build_tab_pages(self):
        self.tab_pages.columnconfigure(1, weight=1)
        
        # Process All pages Checkbox
        self.all_pages_var = tk.BooleanVar(value=True)
        self.all_pages_chk = ttk.Checkbutton(self.tab_pages, text="Process All Pages inside document", variable=self.all_pages_var, command=self.toggle_page_range_fields)
        self.all_pages_chk.grid(row=0, column=0, columnspan=2, sticky='w', pady=8)
        self.bind_desc(self.all_pages_chk, "Process All Pages: If checked, compiles entire input document. Uncheck to extract specific ranges.")

        # Range Inputs
        self.page_frame = ttk.Frame(self.tab_pages, style='Card.TFrame')
        self.page_frame.grid(row=1, column=0, columnspan=2, sticky='ew', pady=8)
        self.page_frame.columnconfigure((1, 3), weight=1)

        ttk.Label(self.page_frame, text="First Page:").grid(row=0, column=0, padx=(0, 10))
        self.first_page_var = tk.StringVar(value="1")
        self.first_page_entry = ttk.Entry(self.page_frame, textvariable=self.first_page_var, width=10)
        self.first_page_entry.grid(row=0, column=1, sticky='w')
        self.bind_desc(self.first_page_entry, "First Page: The starting page index inside the input document (mapped to -dFirstPage).")

        ttk.Label(self.page_frame, text="Last Page:").grid(row=0, column=2, padx=10)
        self.last_page_var = tk.StringVar(value="5")
        self.last_page_entry = ttk.Entry(self.page_frame, textvariable=self.last_page_var, width=10)
        self.last_page_entry.grid(row=0, column=3, sticky='w')
        self.bind_desc(self.last_page_entry, "Last Page: The final page index to compile (mapped to -dLastPage).")
        
        self.toggle_page_range_fields()

    def toggle_page_range_fields(self):
        if self.all_pages_var.get():
            self.first_page_entry.config(state='disabled')
            self.last_page_entry.config(state='disabled')
        else:
            self.first_page_entry.config(state='normal')
            self.last_page_entry.config(state='normal')
        self.update_command_preview()

    def build_tab_colors(self):
        self.tab_colors.columnconfigure(1, weight=1)
        
        ttk.Label(self.tab_colors, text="Color Mapping Strategy:").grid(row=0, column=0, sticky='w', pady=8)
        self.color_var = tk.StringVar(value="Leave Colors Unchanged")
        self.color_combo = ttk.Combobox(self.tab_colors, textvariable=self.color_var, state="readonly")
        self.color_combo['values'] = (
            "Leave Colors Unchanged",
            "Convert to Grayscale (DeviceGray)",
            "Convert to RGB (DeviceRGB)",
            "Convert to CMYK (DeviceCMYK)"
        )
        self.color_combo.grid(row=0, column=1, sticky='ew', pady=8)
        self.bind_desc(self.color_combo, "Color Strategy: Sets process color model (e.g., RGB for screens, CMYK for offset printing, Grayscale for mono).")

    def build_tab_scale(self):
        self.tab_scale.columnconfigure(1, weight=1)
        
        # Left container of options
        selectors_frame = ttk.Frame(self.tab_scale, style='Card.TFrame')
        selectors_frame.grid(row=0, column=0, sticky='nsew', pady=8)
        selectors_frame.columnconfigure(1, weight=1)
        
        ttk.Label(selectors_frame, text="Target Paper Canvas Size:").grid(row=0, column=0, sticky='w', pady=8)
        self.paper_var = tk.StringVar(value="Keep Original Size")
        self.paper_combo = ttk.Combobox(selectors_frame, textvariable=self.paper_var, state="readonly")
        self.paper_combo['values'] = ("Keep Original Size", "A4 Size", "Letter Size", "Legal Size", "A3 Size", "B5 Size")
        self.paper_combo.grid(row=0, column=1, sticky='ew', pady=8)
        self.bind_desc(self.paper_combo, "Paper Size: Sets output canvas dimensions in points (e.g., Letter, A4, Legal).")

        self.fit_page_var = tk.BooleanVar(value=True)
        self.fit_page_chk = ttk.Checkbutton(selectors_frame, text="Auto Scale page contents to fill boundaries (-dPDFFitPage)", variable=self.fit_page_var)
        self.fit_page_chk.grid(row=1, column=0, columnspan=2, sticky='w', pady=8)
        self.bind_desc(self.fit_page_chk, "Auto Scale: Scales contents to fill the target paper boundaries (maps to -dPDFFitPage).")
        
        # Right container: Visual Canvas page simulator
        self.canvas_preview = tk.Canvas(self.tab_scale, width=160, height=220, bg='#09090b', highlightthickness=1, highlightbackground='#27272a')
        self.canvas_preview.grid(row=0, column=1, rowspan=2, padx=(30, 0), sticky='ne')
        self.bind_desc(self.canvas_preview, "Visual Canvas Page Simulator: Real-time visual wireframe representation of your target layout bounds.")
        
        self.draw_canvas_preview()

    def draw_canvas_preview(self):
        self.canvas_preview.delete("all")
        
        paper = self.paper_var.get()
        fit = self.fit_page_var.get()
        
        # Dimensions based on paper type (Aspect ratios)
        aspect_ratio = 0.707 # A4 standard
        if paper == "Letter Size": aspect_ratio = 0.77
        elif paper == "Legal Size": aspect_ratio = 0.60
        elif paper == "A3 Size": aspect_ratio = 0.707
        elif paper == "B5 Size": aspect_ratio = 0.704
        
        c_w, c_h = 160, 220
        p_h = 160
        p_w = int(p_h * aspect_ratio)
        
        x0 = (c_w - p_w) // 2
        y0 = (c_h - p_h) // 2
        x1 = x0 + p_w
        y1 = y0 + p_h
        
        if paper == "Keep Original Size":
            # Draw standard dotted original size wireframe
            self.canvas_preview.create_rectangle(20, 30, 140, 190, fill='#18181f', outline='#52525b', width=1, dash=(4, 4))
            self.canvas_preview.create_text(c_w//2, c_h//2, text="Original Canvas\n(No Re-scaling)", fill='#a1a1aa', font=('Helvetica', 8, 'italic'), justify='center')
        else:
            # Draw paper sheet
            self.canvas_preview.create_rectangle(x0, y0, x1, y1, fill='#ffffff', outline='#3b82f6', width=2)
            
            # Label
            self.canvas_preview.create_text(c_w//2, y0 - 15, text=f"{paper.split(' ')[0]} Layout", fill='#60a5fa', font=('Helvetica', 8, 'bold'))
            
            # Draw content mock with green/amber bounds check
            if fit:
                self.canvas_preview.create_rectangle(x0+8, y0+8, x1-8, y1-8, fill='#eff6ff', outline='#10b981', width=1, dash=(2, 2))
                self.canvas_preview.create_text(c_w//2, c_h//2, text="Scaled\nto Fit", fill='#10b981', font=('Helvetica', 8, 'bold'))
            else:
                self.canvas_preview.create_rectangle(x0-10, y0+15, x1+10, y1-15, fill='#fef3c7', outline='#f59e0b', width=1, dash=(2, 2))
                self.canvas_preview.create_text(c_w//2, c_h//2, text="Fixed Scale\n(May Clip)", fill='#f59e0b', font=('Helvetica', 8, 'bold'))

    def build_tab_security(self):
        self.tab_security.columnconfigure(1, weight=1)
        
        # Passwords
        ttk.Label(self.tab_security, text="User Password (Open):").grid(row=0, column=0, sticky='w', pady=6)
        self.user_pass_var = tk.StringVar()
        self.user_pass_entry = ttk.Entry(self.tab_security, textvariable=self.user_pass_var, show="*")
        self.user_pass_entry.grid(row=0, column=1, sticky='ew', pady=6)
        self.bind_desc(self.user_pass_entry, "User Password: Set password required to open and view the output PDF.")

        ttk.Label(self.tab_security, text="Owner Password (Admin):").grid(row=1, column=0, sticky='w', pady=6)
        self.owner_pass_var = tk.StringVar()
        self.owner_pass_entry = ttk.Entry(self.tab_security, textvariable=self.owner_pass_var, show="*")
        self.owner_pass_entry.grid(row=1, column=1, sticky='ew', pady=6)
        self.bind_desc(self.owner_pass_entry, "Owner Password: Set password required to access printing, editing, and copying restrictions.")

        # Crypt length
        ttk.Label(self.tab_security, text="Encryption Strength:").grid(row=2, column=0, sticky='w', pady=6)
        self.crypt_var = tk.StringVar(value="128-bit RC4 (Standard)")
        self.crypt_combo = ttk.Combobox(self.tab_security, textvariable=self.crypt_var, state="readonly")
        self.crypt_combo['values'] = ("40-bit RC4 (Legacy)", "128-bit RC4 (Standard)", "256-bit AES (Secure PDF 1.7+)")
        self.crypt_combo.grid(row=2, column=1, sticky='ew', pady=6)
        self.bind_desc(self.crypt_combo, "Encryption Strength: Standard RC4 or secure AES algorithms with key lengths up to 256 bits.")

        # Permissions checkboxes
        ttk.Label(self.tab_security, text="User Permissions locks:").grid(row=3, column=0, sticky='nw', pady=6)
        
        perm_frame = ttk.Frame(self.tab_security, style='Card.TFrame')
        perm_frame.grid(row=3, column=1, sticky='ew', pady=6)
        
        self.perm_print_var = tk.BooleanVar(value=True)
        self.perm_print_chk = ttk.Checkbutton(perm_frame, text="Allow Printing", variable=self.perm_print_var)
        self.perm_print_chk.grid(row=0, column=0, sticky='w', pady=2)
        self.bind_desc(self.perm_print_chk, "Allow Printing: If unchecked, locks PDF printing permissions for unauthorized users.")

        self.perm_modify_var = tk.BooleanVar(value=True)
        self.perm_modify_chk = ttk.Checkbutton(perm_frame, text="Allow Editing / Assembling", variable=self.perm_modify_var)
        self.perm_modify_chk.grid(row=1, column=0, sticky='w', pady=2)
        self.bind_desc(self.perm_modify_chk, "Allow Editing: If unchecked, locks the PDF from modifications, rotations, or page extraction.")

        self.perm_copy_var = tk.BooleanVar(value=True)
        self.perm_copy_chk = ttk.Checkbutton(perm_frame, text="Allow Selection & Copying", variable=self.perm_copy_var)
        self.perm_copy_chk.grid(row=2, column=0, sticky='w', pady=2)
        self.bind_desc(self.perm_copy_chk, "Allow Copying: If unchecked, blocks clipboard text selection and content copying.")

    def build_tab_switches(self):
        self.tab_switches.columnconfigure(0, weight=1)
        
        ttk.Label(self.tab_switches, text="Standard Interpreter Switches:").grid(row=0, column=0, sticky='w', pady=(0, 8))
        
        self.sw_nopause = tk.BooleanVar(value=True)
        self.sw_nopause_chk = ttk.Checkbutton(self.tab_switches, text="-dNOPAUSE (Disable interactive canvas pause)", variable=self.sw_nopause)
        self.sw_nopause_chk.grid(row=1, column=0, sticky='w', pady=4)
        self.bind_desc(self.sw_nopause_chk, "dNOPAUSE: Disables interactive pause at page ends, permitting continuous non-blocking compiles.")

        self.sw_batch = tk.BooleanVar(value=True)
        self.sw_batch_chk = ttk.Checkbutton(self.tab_switches, text="-dBATCH (Automatically exit interpreter on finish)", variable=self.sw_batch)
        self.sw_batch_chk.grid(row=2, column=0, sticky='w', pady=4)
        self.bind_desc(self.sw_batch_chk, "dBATCH: Automatically exits the Ghostscript interpreter after compiling the final page.")

        self.sw_safer = tk.BooleanVar(value=True)
        self.sw_safer_chk = ttk.Checkbutton(self.tab_switches, text="-dSAFER (Enforce sandboxed secure executions)", variable=self.sw_safer)
        self.sw_safer_chk.grid(row=3, column=0, sticky='w', pady=4)
        self.bind_desc(self.sw_safer_chk, "dSAFER: Restricts command shell executions and file access to sandboxed, secure directories.")

        self.sw_quiet = tk.BooleanVar(value=False)
        self.sw_quiet_chk = ttk.Checkbutton(self.tab_switches, text="-dQUIET (Suppress stdout compilation notices)", variable=self.sw_quiet)
        self.sw_quiet_chk.grid(row=4, column=0, sticky='w', pady=4)
        self.bind_desc(self.sw_quiet_chk, "dQUIET: Suppresses standard startup notifications and processing updates in stdout.")

        self.sw_nocache = tk.BooleanVar(value=False)
        self.sw_nocache_chk = ttk.Checkbutton(self.tab_switches, text="-dNOOUTERSAVE (Limit outer restore caching)", variable=self.sw_nocache)
        self.sw_nocache_chk.grid(row=5, column=0, sticky='w', pady=4)
        self.bind_desc(self.sw_nocache_chk, "dNOOUTERSAVE: Disables local outer-save restore states to optimize heap memory footprint.")

    # --- Interactive Controller Logic ---

    def bind_desc(self, widget, text):
        def on_enter(e):
            self.desc_var.set(text)
        def on_leave(e):
            self.desc_var.set("Hover over any option to see a detailed explanation of its Ghostscript function.")
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def bind_events(self):
        # Tracing variables to update command preview automatically
        vars_to_watch = [
            self.action_var, self.device_var, self.pdfsettings_var, self.comp_var,
            self.all_pages_var, self.first_page_var, self.last_page_var, self.color_var,
            self.paper_var, self.fit_page_var, self.user_pass_var, self.owner_pass_var,
            self.crypt_var, self.perm_print_var, self.perm_modify_var, self.perm_copy_var,
            self.sw_nopause, self.sw_batch, self.sw_safer, self.sw_quiet, self.sw_nocache,
            self.binary_path_var
        ]

        for var in vars_to_watch:
            var.trace_add("write", lambda *args: self.update_command_preview())

        # Bind Listbox click selects to trigger Page Visual Previews (PREMIUM)
        self.file_listbox.bind("<<ListboxSelect>>", self.on_file_select)
        
        # Click preview canvas to force reload/refresh preview (PREMIUM)
        self.preview_canvas.bind("<Button-1>", lambda e: self.on_file_select())

        # Combobox changes trigger tab specific layouts
        self.action_combo.bind("<<ComboboxSelected>>", self.on_action_change)
        self.paper_combo.bind("<<ComboboxSelected>>", self.on_paper_change)

        # Trace canvas preview updates
        self.paper_var.trace_add("write", lambda *args: self.draw_canvas_preview())
        self.fit_page_var.trace_add("write", lambda *args: self.draw_canvas_preview())

        # Global exit tracking callback to clean up temp files (PREMIUM)
        self.root.protocol("WM_DELETE_WINDOW", self.on_app_exit)

        # Keyboard Shortcut Accelerator bindings (PREMIUM)
        self.root.bind("<Control-o>", lambda e: self.add_files_dialog())
        self.root.bind("<Control-r>", lambda e: self.execute_action())
        self.root.bind("<Control-l>", lambda e: self.clear_console())
        self.root.bind("<Command-o>", lambda e: self.add_files_dialog())
        self.root.bind("<Command-r>", lambda e: self.execute_action())
        self.root.bind("<Command-l>", lambda e: self.clear_console())

    def on_action_change(self, event):
        action = self.get_short_action()
        self.reset_custom_output()
        
        # Adjust Tab renders based on action
        if action == "convert_image":
            self.device_lbl.grid(row=2, column=0, sticky='w', pady=8)
            self.device_combo.grid(row=2, column=1, sticky='ew', pady=8)
            self.res_lbl.grid(row=3, column=0, sticky='w', pady=8)
            self.res_scale_frame.grid(row=3, column=1, sticky='ew', pady=8)
        else:
            self.device_lbl.grid_forget()
            self.device_combo.grid_forget()
            self.res_lbl.grid_forget()
            self.res_scale_frame.grid_forget()

        # Alert if merge changes document counts
        if action != "merge" and len(self.uploaded_files) > 1:
            self.uploaded_files = [self.uploaded_files[0]]
            self.update_file_listbox()
            self.log_message("system", "Queue truncated to single document for non-merging actions.")
            if self.uploaded_files:
                self.file_listbox.select_set(0)
                self.on_file_select()

        self.update_command_preview()

    def on_paper_change(self, event):
        if self.paper_var.get() != "Keep Original Size":
            self.fit_page_chk.grid(row=1, column=0, columnspan=2, sticky='w', pady=8)
        else:
            self.fit_page_chk.grid_forget()
        self.update_command_preview()

    # --- Premium Custom Save Dialog ---
    def reset_custom_output(self):
        self.custom_output_path = ""
        self.output_path_var.set("[Auto Generated]")

    def browse_custom_output(self):
        action = self.get_short_action()
        
        if action == "convert_image":
            dev_str = self.device_var.get()
            if "jpeg" in dev_str or "jpg" in dev_str:
                file_types = [("JPEG Images", "*.jpg"), ("All Files", "*.*")]
                def_ext = ".jpg"
            elif "tiff" in dev_str or "tif" in dev_str:
                file_types = [("TIFF Images", "*.tif"), ("All Files", "*.*")]
                def_ext = ".tif"
            else:
                file_types = [("PNG Images", "*.png"), ("All Files", "*.*")]
                def_ext = ".png"
        elif action == "text_extract":
            file_types = [("Text Documents", "*.txt"), ("All Files", "*.*")]
            def_ext = ".txt"
        elif action == "pdf_to_ps":
            file_types = [("PostScript Files", "*.ps"), ("All Files", "*.*")]
            def_ext = ".ps"
        else:
            file_types = [("PDF Documents", "*.pdf"), ("All Files", "*.*")]
            def_ext = ".pdf"
            
        initial_file = ""
        initial_dir = None
        if len(self.uploaded_files) > 0:
            first = Path(self.uploaded_files[0])
            initial_dir = first.parent
            initial_file = f"{first.stem}-processed{def_ext}"
            
        path = filedialog.asksaveasfilename(
            title="Save Output File As",
            initialdir=initial_dir,
            initialfile=initial_file,
            filetypes=file_types,
            defaultextension=def_ext
        )
        if path:
            self.custom_output_path = path
            self.output_path_var.set(path)
            self.update_command_preview()
            self.log_message("system", f"Custom output destination set: '{path}'")

    # --- Files Queue Management ---

    def add_files_dialog(self):
        action = self.get_short_action()
        self.reset_custom_output()
        
        # Native multi file browser dialog picker
        paths = filedialog.askopenfilenames(
            title="Select Input Documents",
            filetypes=[("Supported Formats", "*.pdf;*.ps;*.eps"), ("PDF Documents", "*.pdf"), ("PostScript Profiles", "*.ps;*.eps"), ("All files", "*.*")]
        )
        
        if not paths:
            return
  
        if action == "merge":
            self.uploaded_files.extend(paths)
            self.log_message("system", f"Added {len(paths)} document(s) to merging queue.")
        else:
            self.uploaded_files = [paths[0]]
            self.log_message("system", f"Loaded document: {Path(paths[0]).name}")

        self.update_file_listbox()
        
        # Auto select first file to trigger preview
        if self.uploaded_files:
            self.file_listbox.select_clear(0, tk.END)
            self.file_listbox.select_set(0)
            self.on_file_select()
            
        self.update_command_preview()

    def remove_selected_file(self):
        selection = self.file_listbox.curselection()
        if not selection:
            return
        
        self.reset_custom_output()
        index = selection[0]
        removed = self.uploaded_files.pop(index)
        self.log_message("system", f"Removed document from selection: {Path(removed).name}")
        
        self.update_file_listbox()
        
        # Reload preview
        if self.uploaded_files:
            self.file_listbox.select_set(0)
            self.on_file_select()
        else:
            self.draw_preview_no_file()
            
        self.update_command_preview()

    def move_file_up(self):
        selection = self.file_listbox.curselection()
        if not selection:
            return
        
        index = selection[0]
        if index == 0:
            return # Already top
        
        # Swap indices
        self.uploaded_files[index], self.uploaded_files[index-1] = self.uploaded_files[index-1], self.uploaded_files[index]
        self.update_file_listbox()
        self.file_listbox.select_set(index-1)
        self.on_file_select()
        self.update_command_preview()

    def move_file_down(self):
        selection = self.file_listbox.curselection()
        if not selection:
            return
        
        index = selection[0]
        if index == len(self.uploaded_files) - 1:
            return # Already bottom
        
        # Swap indices
        self.uploaded_files[index], self.uploaded_files[index+1] = self.uploaded_files[index+1], self.uploaded_files[index]
        self.update_file_listbox()
        self.file_listbox.select_set(index+1)
        self.on_file_select()
        self.update_command_preview()

    def update_file_listbox(self):
        self.file_listbox.delete(0, tk.END)
        for path in self.uploaded_files:
            self.file_listbox.insert(tk.END, Path(path).name)

    # --- Custom Sidebar Presets Loader ---
    
    def load_preset_profile(self, preset_key):
        self.log_message("system", f"Syncing Preset Configurations for Profile: '{preset_key.upper()}'")
        
        # Reset standard pages & custom output overrides
        self.all_pages_var.set(True)
        self.toggle_page_range_fields()
        self.reset_custom_output()

        if preset_key == "compress_web":
            self.action_var.set("Compress/Optimize PDF")
            self.pdfsettings_var.set("Screen (Smallest, web 72 DPI)")
            self.comp_var.set("PDF 1.4")
            self.color_var.set("Leave Colors Unchanged")
            self.paper_var.set("Keep Original Size")
            self.notebook.select(self.tab_compress)
            
        elif preset_key == "render_png":
            self.action_var.set("Render PDF to Image Pages")
            self.device_var.set("PNG - 24-bit RGB (Color) [png16m]")
            self.res_var.set(150.0)
            self.res_val_lbl.config(text="150 DPI")
            self.paper_var.set("Keep Original Size")
            self.notebook.select(self.tab_render)
            
        elif preset_key == "merge_pdfs":
            self.action_var.set("Merge Multiple PDFs")
            self.paper_var.set("Keep Original Size")
            self.notebook.select(self.tab_render)
            
        elif preset_key == "extract_pages":
            self.action_var.set("Extract Page Range")
            self.all_pages_var.set(False)
            self.first_page_var.set("1")
            self.last_page_var.set("3")
            self.toggle_page_range_fields()
            self.notebook.select(self.tab_pages)
            
        elif preset_key == "grayscale":
            self.action_var.set("Convert PDF to Grayscale")
            self.comp_var.set("PDF 1.4")
            self.notebook.select(self.tab_colors)
            
        elif preset_key == "extract_text":
            self.action_var.set("Extract Text Content")
            self.notebook.select(self.tab_render)
            
        elif preset_key == "secure_pdf":
            self.action_var.set("Encrypt PDF Document")
            self.user_pass_var.set("SecretUser123")
            self.owner_pass_var.set("AdminMaster999")
            self.crypt_var.set("128-bit RC4 (Standard)")
            self.perm_print_var.set(True)
            self.perm_modify_var.set(False)
            self.perm_copy_var.set(False)
            self.notebook.select(self.tab_security)

        self.on_action_change(None)
        self.on_paper_change(None)
        self.update_command_preview()

    # --- Command Builder Core ---

    def get_short_action(self):
        val = self.action_var.get()
        mapping = {
            "Compress/Optimize PDF": "compress",
            "Render PDF to Image Pages": "convert_image",
            "Merge Multiple PDFs": "merge",
            "Extract Page Range": "extract_pages",
            "Split PDF to Single Pages": "split",
            "Convert PDF to Grayscale": "grayscale",
            "Extract Text Content": "text_extract",
            "Convert PostScript (PS/EPS) to PDF": "ps_to_pdf",
            "Convert PDF to PostScript (PS)": "pdf_to_ps",
            "Encrypt PDF Document": "security",
            "Resize / Re-scale PDF Canvas": "resize"
        }
        return mapping.get(val, "compress")

    def build_argument_list(self):
        action = self.get_short_action()
        args = []
        
        # 1. Base Binary Path
        args.append(self.binary_path_var.get())
        
        # 2. Standard Interpreter Switches
        if self.sw_nopause.get(): args.append("-dNOPAUSE")
        if self.sw_batch.get(): args.append("-dBATCH")
        if self.sw_safer.get(): args.append("-dSAFER")
        if self.sw_quiet.get(): args.append("-dQUIET")
        if self.sw_nocache.get(): args.append("-dNOOUTERSAVE")

        # 3. Action Parameters Config
        if action == "compress":
            args.append("-sDEVICE=pdfwrite")
            
            comp = self.comp_var.get().split(" ")[1] # "PDF 1.4" -> "1.4"
            args.append(f"-dCompatibilityLevel={comp}")
            
            pdfsettings = self.pdfsettings_var.get()
            s_map = {
                "Default (Standard Quality)": "/default",
                "Screen (Smallest, web 72 DPI)": "/screen",
                "Ebook (Medium quality 150 DPI)": "/ebook",
                "Printer (High quality 300 DPI)": "/printer",
                "Prepress (Highest print quality 300 DPI)": "/prepress"
            }
            args.append(f"-dPDFSETTINGS={s_map.get(pdfsettings, '/default')}")
            
        elif action == "convert_image":
            dev_string = self.device_var.get()
            dev_code = dev_string[dev_string.find("[")+1:dev_string.find("]")]
            args.append(f"-sDEVICE={dev_code}")
            
            dpi = int(self.res_var.get())
            args.append(f"-r{dpi}")
            
        elif action == "merge":
            args.append("-sDEVICE=pdfwrite")
            
        elif action == "extract_pages":
            args.append("-sDEVICE=pdfwrite")
            if not self.all_pages_var.get():
                first = self.first_page_var.get() or "1"
                last = self.last_page_var.get() or first
                args.append(f"-dFirstPage={first}")
                args.append(f"-dLastPage={last}")
                
        elif action == "split":
            args.append("-sDEVICE=pdfwrite")
            
        elif action == "grayscale":
            args.append("-sDEVICE=pdfwrite")
            comp = self.comp_var.get().split(" ")[1]
            args.append(f"-dCompatibilityLevel={comp}")
            args.append("-sColorConversionStrategy=Gray")
            args.append("-dProcessColorModel=/DeviceGray")
            
        elif action == "text_extract":
            args.append("-sDEVICE=txtwrite")
            
        elif action == "ps_to_pdf":
            args.append("-sDEVICE=pdfwrite")
            
        elif action == "pdf_to_ps":
            args.append("-sDEVICE=ps2write")
            
        elif action == "security":
            args.append("-sDEVICE=pdfwrite")
            
            if self.user_pass_var.get().strip():
                args.append(f"-sUserPassword={self.user_pass_var.get().strip()}")
            if self.owner_pass_var.get().strip():
                args.append(f"-sOwnerPassword={self.owner_pass_var.get().strip()}")
                
            # RC4 owner permissions masks
            crypt_str = self.crypt_var.get()
            key_len = 128
            if "40-bit" in crypt_str: key_len = 40
            elif "256-bit" in crypt_str: key_len = 256
            
            encrypt_r = 2
            if key_len == 128: encrypt_r = 3
            elif key_len == 256: encrypt_r = 4
            
            args.append(f"-dEncryptionR={encrypt_r}")
            args.append(f"-dKeyLength={key_len}")
            
            # Bitwise calculations
            perm = -4 
            perm_mask = 0
            if not self.perm_print_var.get(): perm_mask += 60
            if not self.perm_modify_var.get(): perm_mask += 8
            if not self.perm_copy_var.get(): perm_mask += 16
            if perm_mask > 0:
                perm = -4 - perm_mask
            args.append(f"-dPermissions={perm}")
            
        elif action == "resize":
            args.append("-sDEVICE=pdfwrite")
            paper = self.paper_var.get()
            
            sizes = {
                "A4 Size": { 'w': 595, 'h': 842 },
                "Letter Size": { 'w': 612, 'h': 792 },
                "Legal Size": { 'w': 612, 'h': 1008 },
                "A3 Size": { 'w': 842, 'h': 1191 },
                "B5 Size": { 'w': 499, 'h': 709 }
            }
            
            if paper != "Keep Original Size":
                canvas = sizes.get(paper, { 'w': 595, 'h': 842 })
                args.append(f"-dDEVICEWIDTHPOINTS={canvas['w']}")
                args.append(f"-dDEVICEHEIGHTPOINTS={canvas['h']}")
                if self.fit_page_var.get():
                    args.append("-dPDFFitPage")

        # 4. Output Naming Builder (Checks for custom destination path)
        if self.custom_output_path:
            out_file = self.custom_output_path
        elif len(self.uploaded_files) > 0:
            first_path = Path(self.uploaded_files[0])
            base_name = first_path.stem
            parent_dir = first_path.parent
            
            if action == "convert_image":
                dev_str = self.device_var.get()
                ext = ".png"
                if "jpeg" in dev_str or "jpg" in dev_str: ext = ".jpg"
                elif "tiff" in dev_str or "tif" in dev_str: ext = ".tif"
                out_file = str(parent_dir / f"{base_name}-page-%d{ext}")
                
            elif action == "split":
                out_file = str(parent_dir / f"{base_name}-page-%d.pdf")
            elif action == "text_extract":
                out_file = str(parent_dir / f"{base_name}.txt")
            elif action == "pdf_to_ps":
                out_file = str(parent_dir / f"{base_name}.ps")
            elif action == "ps_to_pdf":
                out_file = str(parent_dir / f"{base_name}.pdf")
            else:
                out_file = str(parent_dir / f"{base_name}-processed.pdf")
        else:
            # Fallback mock values
            if action == "convert_image":
                out_file = "page-%d.png"
            elif action == "split":
                out_file = "page-%d.pdf"
            elif action == "text_extract":
                out_file = "output.txt"
            elif action == "pdf_to_ps":
                out_file = "output.ps"
            elif action == "ps_to_pdf":
                out_file = "output.pdf"
            else:
                out_file = "output.pdf"

        args.append(f"-sOutputFile={out_file}")

        # 5. Append Input Documents
        if len(self.uploaded_files) > 0:
            for path in self.uploaded_files:
                args.append(path)
        else:
            if action == "ps_to_pdf":
                args.append("input.ps")
            else:
                args.append("input.pdf")

        return args

    def update_command_preview(self):
        try:
            args = self.build_argument_list()
            action = self.get_short_action()
            
            # Configure custom syntax tags inside text
            self.cmd_text.tag_configure('binary', foreground='#60a5fa', font=('Consolas' if self.os_type == 'Windows' else 'Courier', 10, 'bold'))
            self.cmd_text.tag_configure('switch_d', foreground='#34d399') # Emerald
            self.cmd_text.tag_configure('switch_s', foreground='#fbbf24') # Amber
            self.cmd_text.tag_configure('output_val', foreground='#f87171') # Crimson Red
            self.cmd_text.tag_configure('file_path', foreground='#a1a1aa')
            self.cmd_text.tag_configure('default', foreground='#e2e8f0')
            
            self.cmd_text.config(state='normal')
            self.cmd_text.delete("1.0", tk.END)
            
            first = True
            for arg in args:
                # Format arguments that contain spaces, equals, or slashes securely
                if " " in arg or "=" in arg or "'" in arg or '"' in arg or "\\" in arg:
                    if self.os_type == 'Windows':
                        escaped = arg.replace('"', '\\"')
                        display_str = f'"{escaped}"'
                    else:
                        escaped = arg.replace("'", "'\\''")
                        display_str = f"'{escaped}'"
                else:
                    display_str = arg
                
                # Append with correct highlighting and IDE-tabs tags (PREMIUM)
                if first:
                    self.cmd_text.insert(tk.END, display_str + " ", ('binary', 'goto_render'))
                    first = False
                elif arg.startswith("-dFirstPage") or arg.startswith("-dLastPage"):
                    self.cmd_text.insert(tk.END, display_str + " ", ('switch_d', 'goto_pages'))
                elif arg.startswith("-dPDFSETTINGS") or arg.startswith("-dCompatibilityLevel"):
                    self.cmd_text.insert(tk.END, display_str + " ", ('switch_d', 'goto_compress'))
                elif action == "convert_image" and (arg.startswith("-sDEVICE") or arg.startswith("-r")):
                    self.cmd_text.insert(tk.END, display_str + " ", ('switch_s', 'goto_render'))
                elif arg.startswith("-sColorConversionStrategy") or arg.startswith("-dProcessColorModel"):
                    self.cmd_text.insert(tk.END, display_str + " ", ('switch_s', 'goto_colors'))
                elif arg.startswith("-dDEVICEWIDTHPOINTS") or arg.startswith("-dDEVICEHEIGHTPOINTS") or arg.startswith("-dPDFFitPage"):
                    self.cmd_text.insert(tk.END, display_str + " ", ('switch_d', 'goto_scale'))
                elif arg.startswith("-sUserPassword") or arg.startswith("-sOwnerPassword") or arg.startswith("-dEncryptionR") or arg.startswith("-dKeyLength") or arg.startswith("-dPermissions"):
                    self.cmd_text.insert(tk.END, display_str + " ", ('switch_s', 'goto_security'))
                elif arg.startswith("-dNOPAUSE") or arg.startswith("-dBATCH") or arg.startswith("-dSAFER") or arg.startswith("-dQUI") or arg.startswith("-dNOOUTERSAVE"):
                    self.cmd_text.insert(tk.END, display_str + " ", ('switch_d', 'goto_switches'))
                elif arg.startswith("-sOutputFile="):
                    self.cmd_text.insert(tk.END, display_str + " ", ('output_val', 'goto_render'))
                elif os.path.exists(arg) or any(f in arg for f in self.uploaded_files):
                    self.cmd_text.insert(tk.END, display_str + " ", 'file_path')
                else:
                    self.cmd_text.insert(tk.END, display_str + " ", 'default')
            
            self.cmd_text.config(state='disabled')
        except Exception:
            pass

    def copy_command_clipboard(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.cmd_text.get("1.0", tk.END).strip())
        self.log_message("system", "Copy success! Ghostscript command copied to clipboard.")

    # --- Clickable Hyperlinked Tag Redirect Engine (PREMIUM) ---
    def setup_highlight_binds(self):
        tabs = {
            'goto_render': self.tab_render,
            'goto_compress': self.tab_compress,
            'goto_pages': self.tab_pages,
            'goto_colors': self.tab_colors,
            'goto_scale': self.tab_scale,
            'goto_security': self.tab_security,
            'goto_switches': self.tab_switches
        }
        
        for tag, tab in tabs.items():
            self.cmd_text.tag_bind(tag, '<Enter>', lambda e, t=tag: self.on_tag_enter(t))
            self.cmd_text.tag_bind(tag, '<Leave>', lambda e, t=tag: self.on_tag_leave(t))
            self.cmd_text.tag_bind(tag, '<Button-1>', lambda e, tb=tab: self.notebook.select(tb))

    def on_tag_enter(self, tag):
        self.cmd_text.config(cursor="hand2")
        font_name = 'Consolas' if self.os_type == 'Windows' else 'Courier'
        self.cmd_text.tag_configure(tag, font=(font_name, 10, 'underline', 'bold'))
        
        tab_names = {
            'goto_render': "Format & Render tab",
            'goto_compress': "Compression tab",
            'goto_pages': "Page Range tab",
            'goto_colors': "Colors tab",
            'goto_scale': "Scale & Size tab",
            'goto_security': "Security tab",
            'goto_switches': "Switches tab"
        }
        self.desc_var.set(f"Click this argument to navigate directly to the {tab_names.get(tag, 'corresponding')} settings.")
        
    def on_tag_leave(self, tag):
        self.cmd_text.config(cursor="")
        font_name = 'Consolas' if self.os_type == 'Windows' else 'Courier'
        self.cmd_text.tag_configure(tag, font=(font_name, 10, 'bold' if tag != 'default' else 'normal'))
        self.desc_var.set("Hover over any option to see a detailed explanation of its Ghostscript function.")

    # --- Asynchronous Document Page Previewer Engine (PREMIUM) ---

    def on_file_select(self, event=None):
        selection = self.file_listbox.curselection()
        if not selection:
            return
        
        index = selection[0]
        file_path = self.uploaded_files[index]
        
        self.current_preview_page = 1
        self.total_preview_pages = 1
        
        # Fire background count query or render
        if file_path.lower().endswith('.pdf'):
            self.trigger_background_page_count(file_path)
        else:
            # Postscript / non-PDF formats may only have 1 visible page
            self.trigger_background_preview_render(file_path, 1)

    def trigger_background_page_count(self, file_path):
        binary = self.binary_path_var.get().strip()
        if not shutil.which(binary) and not os.path.exists(binary):
            self.draw_preview_offline()
            return
            
        t = threading.Thread(target=self.run_page_count_subprocess, args=(file_path,))
        t.daemon = True
        t.start()

    def run_page_count_subprocess(self, file_path):
        binary = self.binary_path_var.get().strip()
        escaped_path = file_path.replace("\\", "/")
        ps_code = f"({escaped_path}) (r) file runpdfbegin pdfpagecount = quit"
        
        args = [binary, "-q", "-dNODISPLAY", "-c", ps_code]
        
        try:
            cf = subprocess.CREATE_NO_WINDOW if self.os_type == 'Windows' else 0
            res = subprocess.run(
                args,
                capture_output=True,
                text=True,
                creationflags=cf,
                timeout=3.0
            )
            output = res.stdout.strip()
            if output.isdigit():
                pages = int(output)
                self.process_queue.put(('preview_page_count', (pages, file_path)))
            else:
                self.process_queue.put(('preview_page_count', (1, file_path)))
        except Exception:
            self.process_queue.put(('preview_page_count', (1, file_path)))

    def trigger_background_preview_render(self, file_path, page):
        binary = self.binary_path_var.get().strip()
        if not shutil.which(binary) and not os.path.exists(binary):
            self.draw_preview_offline()
            return
            
        self.draw_preview_loading()
        
        t = threading.Thread(target=self.run_preview_render_subprocess, args=(file_path, page))
        t.daemon = True
        t.start()

    def run_preview_render_subprocess(self, file_path, page):
        binary = self.binary_path_var.get().strip()
        
        # Sanitize temp name using md5 hash of path
        h = hashlib.md5(file_path.encode('utf-8')).hexdigest()[:8]
        temp_dir = tempfile.gettempdir()
        temp_png = os.path.join(temp_dir, f"gs_prev_{h}_{page}.png")
        
        if temp_png not in self.temp_preview_files:
            self.temp_preview_files.append(temp_png)
            
        # Vector-raster fit in exactly 180x240 pixels for Tkinter PhotoImage compatibility
        args = [
            binary,
            "-dNOPAUSE", "-dBATCH", "-dSAFER", "-dQUIET",
            "-sDEVICE=png16m",
            "-g180x240",
            "-dPDFFitPage",
            f"-dFirstPage={page}",
            f"-dLastPage={page}",
            f"-sOutputFile={temp_png}",
            file_path
        ]
        
        try:
            cf = subprocess.CREATE_NO_WINDOW if self.os_type == 'Windows' else 0
            proc = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=cf
            )
            proc.wait()
            
            if proc.returncode == 0 and os.path.exists(temp_png):
                self.process_queue.put(('preview_ready', temp_png))
            else:
                self.process_queue.put(('preview_error', f"Exit status code: {proc.returncode}"))
        except Exception as e:
            self.process_queue.put(('preview_error', str(e)))

    def load_prev_preview_page(self):
        if self.current_preview_page > 1:
            self.current_preview_page -= 1
            selection = self.file_listbox.curselection()
            if selection:
                file_path = self.uploaded_files[selection[0]]
                self.trigger_background_preview_render(file_path, self.current_preview_page)

    def load_next_preview_page(self):
        if self.current_preview_page < self.total_preview_pages:
            self.current_preview_page += 1
            selection = self.file_listbox.curselection()
            if selection:
                file_path = self.uploaded_files[selection[0]]
                self.trigger_background_preview_render(file_path, self.current_preview_page)

    # --- Visual Vector Canvas states drawing ---
    def draw_preview_no_file(self):
        self.preview_canvas.delete("all")
        self.preview_canvas.create_rectangle(15, 20, 165, 220, fill='#18181f', outline='#52525b', width=1, dash=(4, 4))
        self.preview_canvas.create_text(90, 120, text="No Document Loaded\n\nAdd files in the left column\nto view visual preview.", fill='#a1a1aa', font=('Helvetica', 8, 'italic'), justify='center')
        self.page_num_lbl.config(text="Page 0 of 0", foreground=self.colors['fg_slate'])
        self.prev_page_btn.config(state='disabled')
        self.next_page_btn.config(state='disabled')

    def draw_preview_offline(self):
        self.preview_canvas.delete("all")
        self.preview_canvas.create_rectangle(15, 20, 165, 220, fill='#18181f', outline='#ef4444', width=1, dash=(2, 2))
        self.preview_canvas.create_text(90, 120, text="Ghostscript Offline\n\nInstall Ghostscript\nto activate live visual\npage previewing.", fill='#ef4444', font=('Helvetica', 8, 'bold'), justify='center')
        self.page_num_lbl.config(text="Page 0 of 0", foreground='#ef4444')
        self.prev_page_btn.config(state='disabled')
        self.next_page_btn.config(state='disabled')

    def draw_preview_loading(self):
        self.preview_canvas.delete("all")
        self.preview_canvas.create_rectangle(15, 20, 165, 220, fill='#18181f', outline='#3b82f6', width=1)
        self.preview_canvas.create_text(90, 120, text="🔄\n\nRendering page\npreview...", fill='#3b82f6', font=('Helvetica', 9, 'bold'), justify='center')

    def display_preview_image(self, file_path):
        try:
            self.preview_canvas.delete("all")
            self.current_photo_image = tk.PhotoImage(file=file_path)
            self.preview_canvas.create_image(90, 120, image=self.current_photo_image, anchor='center')
            self.update_preview_navigation()
        except Exception as e:
            self.display_preview_error(str(e))

    def display_preview_error(self, error_msg):
        self.preview_canvas.delete("all")
        self.preview_canvas.create_rectangle(15, 20, 165, 220, fill='#18181f', outline='#ef4444', width=1)
        self.preview_canvas.create_text(90, 120, text=f"⚠️ Render Error\n\nUnable to display page.\n{error_msg[:30]}...", fill='#ef4444', font=('Helvetica', 8), justify='center')
        self.update_preview_navigation()

    def update_preview_navigation(self):
        self.page_num_lbl.config(text=f"Page {self.current_preview_page} of {self.total_preview_pages}", foreground=self.colors['accent_cyan'])
        
        if self.current_preview_page > 1:
            self.prev_page_btn.config(state='normal')
        else:
            self.prev_page_btn.config(state='disabled')
            
        if self.current_preview_page < self.total_preview_pages:
            self.next_page_btn.config(state='normal')
        else:
            self.next_page_btn.config(state='disabled')

    # --- Asynchronous Thread Execution Engine ---

    def execute_action(self):
        if len(self.uploaded_files) == 0:
            messagebox.showwarning("Input Required", "Please load at least one source file in the left queue column.")
            return

        binary = self.binary_path_var.get().strip()
        
        # Verify binary exists
        if not shutil.which(binary) and not os.path.exists(binary):
            self.log_message("error", f"Execution failed: The selected binary '{binary}' cannot be located.")
            self.log_message("error", "If Ghostscript is not in your system PATH, use settings browse folder option to override.")
            messagebox.showerror("Binary Not Found", f"Cannot execute: '{binary}' could not be located.\n\nPlease install Ghostscript or browse for your local binary.")
            return

        # Prepare UI locks
        self.execution_active = True
        self.exec_btn.config(state='disabled')
        self.clear_console()
        
        # Write CLI execution prompts
        args = self.build_argument_list()
        self.log_message("prompt", f"admin@ghostscript:~$ " + " ".join(args))
        self.log_message("system", "Launching Ghostscript in background thread...")

        # Fire background subprocess
        self.process_thread = threading.Thread(target=self.run_gs_subprocess, args=(args,))
        self.process_thread.daemon = True
        self.process_thread.start()

        # Start poll updates
        self.root.after(50, self.poll_subprocess_queue)

    def run_gs_subprocess(self, args):
        try:
            self.active_process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True,
                creationflags=subprocess.CREATE_NO_WINDOW if self.os_type == 'Windows' else 0
            )

            # Asynchronous line readers
            def read_stream(stream, tag):
                for line in iter(stream.readline, ''):
                    self.process_queue.put((tag, line))
                stream.close()

            t_out = threading.Thread(target=read_stream, args=(self.active_process.stdout, 'stdout'))
            t_err = threading.Thread(target=read_stream, args=(self.active_process.stderr, 'error'))
            
            t_out.daemon = True
            t_err.daemon = True
            
            t_out.start()
            t_err.start()

            # Wait for finish
            self.active_process.wait()
            exit_code = self.active_process.returncode
            self.process_queue.put(('finished', exit_code))

        except Exception as e:
            self.process_queue.put(('error', f"Fatal Thread Error: {str(e)}\n"))
            self.process_queue.put(('finished', -1))

    def poll_subprocess_queue(self):
        try:
            while True:
                tag, data = self.process_queue.get_nowait()
                
                if tag == 'finished':
                    self.execution_active = False
                    self.exec_btn.config(state='normal')
                    
                    if data == 0:
                        self.log_message("success", f"\nGhostscript compilation finished successfully! Exit Code ({data})")
                        args = self.build_argument_list()
                        out_arg = [arg for arg in args if arg.startswith("-sOutputFile=")]
                        if out_arg:
                            out_path = out_arg[0].split("=")[1]
                            self.log_message("success", f"Generated Output File: {out_path}")
                    else:
                        self.log_message("error", f"\nGhostscript execution failed or was aborted. Exit Code ({data})")
                    return
                
                # Dynamic page count complete
                elif tag == 'preview_page_count':
                    pages, file_path = data
                    self.total_preview_pages = pages
                    self.update_preview_navigation()
                    self.trigger_background_preview_render(file_path, 1)
                    
                # Document page render complete
                elif tag == 'preview_ready':
                    self.display_preview_image(data)
                    
                # Document render failed
                elif tag == 'preview_error':
                    self.display_preview_error(data)
                
                else:
                    self.log_message(tag, data.rstrip('\n'))
                    
        except queue.Empty:
            pass

        if self.execution_active:
            self.root.after(50, self.poll_subprocess_queue)

    # --- Helper Utilities (Settings, Logs, OS Detectors) ---

    def detect_default_gs_binary(self):
        if self.os_type == 'Windows':
            if shutil.which("gswin64c.exe"): return "gswin64c.exe"
            if shutil.which("gswin32c.exe"): return "gswin32c.exe"
            
            prog_files = os.environ.get("ProgramFiles", "C:\\Program Files")
            gs_dir = Path(prog_files) / "gs"
            if gs_dir.exists():
                binaries = list(gs_dir.glob("gs*/bin/gswin64c.exe"))
                if binaries:
                    return str(binaries[-1])
            return "gswin64c.exe"
        else:
            if shutil.which("gs"): return "gs"
            if os.path.exists("/opt/homebrew/bin/gs"): return "/opt/homebrew/bin/gs"
            if os.path.exists("/usr/local/bin/gs"): return "/usr/local/bin/gs"
            return "gs"

    def check_binary_availability(self):
        binary = self.binary_path_var.get()
        if shutil.which(binary) or os.path.exists(binary):
            try:
                cf = subprocess.CREATE_NO_WINDOW if self.os_type == 'Windows' else 0
                res = subprocess.run([binary, "--version"], capture_output=True, text=True, creationflags=cf, timeout=1.5)
                version = res.stdout.strip()
                self.status_badge_val.set(f"● ACTIVE (v{version})")
                self.status_lbl.config(bg='#022c22', fg=self.colors['success'])
                self.log_message("success", f"Ghostscript verified! Path: '{binary}' (Version {version})")
            except Exception:
                self.status_badge_val.set("● ACTIVE (Unresponsive)")
                self.status_lbl.config(bg='#451a03', fg=self.colors['warning'])
                self.log_message("warning", f"Ghostscript binary found but unresponsive: '{binary}'")
        else:
            self.status_badge_val.set("● OFFLINE (Not Installed)")
            self.status_lbl.config(bg='#450a0a', fg=self.colors['error'])
            self.log_message("error", f"Ghostscript executable NOT detected: '{binary}' is not in system PATH.")

    def browse_binary_override(self):
        path = filedialog.askopenfilename(
            title="Browse Ghostscript Executable",
            filetypes=[("Executables", "*.exe;gs"), ("All Files", "*.*")]
        )
        if path:
            self.binary_path_var.set(path)
            self.check_binary_availability()
            self.save_config()
            self.update_command_preview()

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    data = json.load(f)
                    override = data.get("gs_binary_path")
                    if override and (os.path.exists(override) or shutil.which(override)):
                        self.gs_binary = override
            except Exception:
                pass

    def save_config(self):
        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump({"gs_binary_path": self.binary_path_var.get()}, f)
        except Exception:
            pass

    def log_message(self, tag, text):
        self.term_logs.config(state='normal')
        
        symbols = {
            'system': '[SYSTEM]',
            'prompt': '',
            'success': '[SUCCESS]',
            'error': '[ERROR]',
            'stdout': ''
        }
        
        sym = symbols.get(tag, '[INFO]')
        line_content = f"{sym} {text}\n" if sym else f"{text}\n"
        
        self.term_logs.insert(tk.END, line_content, tag)
        self.term_logs.config(state='disabled')
        self.term_logs.see(tk.END)

    def clear_console(self):
        self.term_logs.config(state='normal')
        self.term_logs.delete("1.0", tk.END)
        self.term_logs.config(state='disabled')
        self.log_message("system", "Console cleared.")

    def on_app_exit(self):
        # Premium cleanup: wipe clean all temporary page PNG files
        for temp_png in self.temp_preview_files:
            try:
                if os.path.exists(temp_png):
                    os.remove(temp_png)
            except Exception:
                pass
        self.root.destroy()

def main():
    root = tk.Tk()
    app = GhostscriptGUI(root)
    
    # Enable OS high DPI scaling support if available
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
        
    root.mainloop()

if __name__ == "__main__":
    main()
