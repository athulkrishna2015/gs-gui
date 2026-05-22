# Walkthrough - Native Cross-Platform Ghostscript GUI

A standalone, native, zero-dependency, and fully cross-platform desktop GUI application for **Ghostscript (gs)** built in Python 3 using its standard **Tkinter** user interface toolkit. 

The application is written to:
`[gs_gui.py](file:///mnt/0946E88701BE265B/portable/gs-gui/gs_gui.py)`

---

## 💎 Desktop Native Capabilities

1. **Zero Setup & Installation**: Runs natively on Windows, macOS, and Linux without requiring `pip install` or package configurations. Just standard Python 3.
2. **Platform Binary Diagnostics**:
   - Automatically probes your operating system at startup.
   - Searches your system environment's PATH (using `shutil.which`) for `gs` on Unix/Mac or `gswin64c.exe`/`gswin32c.exe` on Windows.
   - Automatically scans standard program directories on Windows (e.g., `C:\Program Files\gs\`).
   - Includes a native "Browse" button to load custom executable paths, storing your preference persistently in `~/.gs_gui_config.json`.
3. **Safe Shell-Less Subprocess Engine**: Compiles option values into argument lists (`["gs", "-dNOPAUSE", ...]`) fed directly to `subprocess.Popen`. This bypasses OS shell parsers entirely, guaranteeing absolute security and perfect handling of files containing spaces or special characters.
4. **Asynchronous Stream Logging**: Spins up background reading threads (`threading.Thread`) to pipe `stdout` and `stderr` streams line-by-line in real-time, preventing the desktop window from freezing during heavy processing.
5. **Modern Graphite Visual Theme**: Uses a customized `'clam'` theme in `ttk.Style` to create a beautiful, uniform, slate-charcoal interface with custom glowing selection tabs, clean input borders, and responsive button states.

---

## 🚀 How to Run & Use the Native App

### Prerequisite
Ensure you have **Python 3** installed on your system. Python is pre-installed on macOS and almost all Linux distributions. On Windows, you can install it from the Microsoft Store or Python.org.

### Quick Start
Open your system shell (Terminal on Linux/macOS, or CMD/PowerShell on Windows) and run:

```bash
# Navigate to the portable directory
cd /mnt/0946E88701BE265B/portable/gs-gui

# Run the standalone script
python3 gs_gui.py
```
*(On Windows, you can simply type `python gs_gui.py` or double-click the file inside your file explorer!)*

---

## 🎨 Interactive Layout Tour

- **1. Left Panel (Source Queue & Presets)**:
  - Click **Add File(s)** to open your operating system's native file explorer and select PDF, PS, or EPS files.
  - For merging, select a file inside the native list box and use the **▲ Up** and **▼ Down** buttons to re-sequence. Click **Remove** to delete items.
  - Click any **Quick Preset** button (e.g., *Optimize for Web*, *Render PNGs*, *Secure PDF*) to instantly load pre-configured parameters and automatically shift Notebook tabs to the relevant section!
- **2. Central Panel (Notebook Tab Options)**:
  - Tweak parameters across Format & Render, Compression, Page Range, Color Spaces, Paper Canvas Scaling, Security, and Switches.
- **3. Right Panel (Command Preview & Settings)**:
  - View the exact compiled `gs` shell command updating in real-time inside the cyan code previewer. Click **Copy Command** to clipboard.
  - View current Ghostscript Binary Path status. If it reports "NOT FOUND", click the **Browse (...)** button to navigate and set your local `gs` binary executable path.
  - Click **⚡ Run Action** to execute!
- **4. Bottom Panel (Embedded Terminal Console)**:
  - Displays the live compilation stdout/stderr streams line-by-line with custom color logs (Cyan for system events, Slate for printouts, Green for success, Red for errors, Yellow for terminal prompts).

---

## ⚙️ Argument Compile Reference

The dynamic command compiler translates user interface values into strictly compliant Ghostscript arguments:

| Option Group | UI Variable | Mapped Shell Argument |
| :--- | :--- | :--- |
| **Render & Format** | Primary Action Dropdown | `-sDEVICE=pdfwrite`, `ps2write`, `txtwrite`, `png16m`, `jpeg`, etc. |
| **Render & Format** | Resolution Slider | `-r[dpi]` (range 72 to 600 DPI) |
| **Compression** | Quality Presets | `-dPDFSETTINGS=/screen`, `/ebook`, `/printer`, `/prepress`, `/default` |
| **Compression** | Version Compatibility | `-dCompatibilityLevel=1.3` to `1.7` |
| **Page Range** | Custom Range Inputs | `-dFirstPage=[num] -dLastPage=[num]` |
| **Colors** | Conversion Profiles | `-sColorConversionStrategy=Gray -dProcessColorModel=/DeviceGray` |
| **Scale & Size** | Target Paper Layout | `-dDEVICEWIDTHPOINTS=[w] -dDEVICEHEIGHTPOINTS=[h]` (e.g. A4, Letter) |
| **Scale & Size** | Scale Fitting | `-dPDFFitPage` |
| **Security** | User / Owner Passwords | `-sUserPassword=[pass] -sOwnerPassword=[pass]` |
| **Security** | Encryption strength | `-dEncryptionR=2/3/4 -dKeyLength=40/128/256` |
| **Security** | Permission Locks | `-dPermissions=[calculated_bitwise_negative_mask]` |
| **Switches** | Toggle checkbuttons | `-dNOPAUSE`, `-dBATCH`, `-dSAFER`, `-dQUIET`, `-dNOOUTERSAVE` |

---

## 🛠️ Verification Checklist

### 1. Verification of Binary Status
- Upon starting the script, check the top-right status badge:
  - Green `FOUND` with version string: Your local Ghostscript is correctly in your system PATH and ready to run.
  - Yellow `FOUND (Unresponsive)`: The binary exists, but standard version requests timed out.
  - Red `NOT FOUND`: Ghostscript is missing from PATH. Use the Settings override browse button to select it manually.

### 2. Verification of Command Preview
- Toggle the **PDF Compression Preset** tab to "Screen". Observe that the command preview changes to include `-dPDFSETTINGS=/screen`.
- Clear the all-pages checkbox, type page ranges 2 to 4, and observe `-dFirstPage=2 -dLastPage=4` is added.
- Add three files to the queue, click "Merge Multiple PDFs" action preset, and check that all three file paths are correctly concatenated at the end of the compiled command.

### 3. Verification of Subprocess Streaming
- Load a local PDF. Select a quality preset and click **⚡ Run Action**.
- Confirm that the terminal widget clears and immediately prints the green launch indicators.
- Observe the line-by-line output of Ghostscript (e.g. page counts, fonts loading, library versions) streaming into the terminal window.
- Verify that the processed file has been written into the source file's directory with the standard `-processed` suffix.
