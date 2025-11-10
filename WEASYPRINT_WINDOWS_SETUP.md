# WeasyPrint Installation Guide for Windows

## Problem
WeasyPrint requires GTK+ runtime libraries on Windows. The error you're seeing:
```
OSError: cannot load library 'libgobject-2.0-0': error 0x7e
```
means GTK+ is not installed or not in your PATH.

## Solution: Install GTK+ Runtime

### Step 1: Download GTK+ Runtime

1. Visit: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases
2. Download the latest **GTK3-Runtime** installer for Windows 64-bit
   - Look for: `gtk3-runtime-3.24.XX-YYYY-MM-DD-ts-win64.exe`
   - Example: `gtk3-runtime-3.24.31-2022-01-10-ts-win64.exe`

### Step 2: Install GTK+ Runtime

1. Run the downloaded installer
2. **IMPORTANT**: During installation, make sure to check:
   - ✅ "Add GTK+ to the system PATH for all users" (recommended)
   - OR "Add GTK+ to the system PATH for the current user"
3. Complete the installation
4. **Restart your terminal/IDE/Python environment** after installation

### Step 3: Verify Installation

Run the diagnostic script:
```bash
cd backend
python install_gtk_windows.py
```

Or manually check:
```bash
# Check if GTK+ is in PATH
echo %PATH%

# Check if libgobject exists
dir "C:\Program Files\GTK3-Runtime\bin\libgobject-2.0-0.dll"
```

### Step 4: Install WeasyPrint (if not already installed)

```bash
pip install weasyprint
```

### Step 5: Test WeasyPrint

```python
from weasyprint import HTML

html = "<html><body><h1>Test</h1></body></html>"
HTML(string=html).write_pdf("test.pdf")
print("Success! PDF generated.")
```

## Alternative Installation Methods

### Method 1: Manual PATH Addition

If GTK+ is installed but not in PATH:

1. Find your GTK+ installation (usually `C:\Program Files\GTK3-Runtime\bin`)
2. Add it to System PATH:
   - Right-click "This PC" → Properties → Advanced System Settings
   - Click "Environment Variables"
   - Under "System variables", find "Path" and click "Edit"
   - Click "New" and add: `C:\Program Files\GTK3-Runtime\bin`
   - Click OK on all dialogs
3. **Restart your terminal/IDE**

### Method 2: Using Conda (if you have Anaconda/Miniconda)

```bash
conda install -c conda-forge weasyprint
```

This installs GTK+ dependencies automatically.

### Method 3: Using Chocolatey (if you have it)

```bash
choco install gtkruntime
pip install weasyprint
```

## Troubleshooting

### Issue: GTK+ installed but still getting errors

1. **Restart your terminal/IDE** - PATH changes require a restart
2. **Verify PATH**: Run `python install_gtk_windows.py` to check
3. **Check installation location**: GTK+ might be in a different location
4. **Reinstall GTK+**: Uninstall and reinstall, making sure to add to PATH

### Issue: "DLL load failed"

1. Install Visual C++ Redistributables:
   - Download from: https://aka.ms/vs/17/release/vc_redist.x64.exe
   - Install and restart
2. Make sure you downloaded the 64-bit version of GTK+ (for 64-bit Python)

### Issue: Still not working

1. Try installing GTK+ to a simpler path like `C:\GTK3-Runtime`
2. Manually add the `bin` folder to PATH
3. Restart your computer
4. Verify with: `python install_gtk_windows.py`

## Quick Installation Script

Run this batch file for automated installation guidance:
```bash
install_weasyprint_windows.bat
```

## Verification

After installation, run:
```bash
python install_gtk_windows.py
```

You should see:
```
[OK] Found GTK+ in PATH: C:\Program Files\GTK3-Runtime\bin
[OK] Found libgobject-2.0-0.dll
[OK] WeasyPrint imported successfully
[OK] PDF generation test successful!
[SUCCESS] WeasyPrint is ready to use
```

## Need Help?

If you continue to have issues:
1. Check the WeasyPrint documentation: https://weasyprint.org/
2. Check GTK+ installation: https://www.gtk.org/docs/installations/windows/
3. Verify Python and GTK+ are both 64-bit (or both 32-bit)

