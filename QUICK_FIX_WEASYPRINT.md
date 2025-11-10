# Quick Fix: WeasyPrint on Windows

## The Problem
You're getting this error:
```
OSError: cannot load library 'libgobject-2.0-0': error 0x7e
```

This means **GTK+ Runtime is not installed** on your Windows machine.

## The Solution (Choose One)

### Option 1: Automated Installation (Recommended)

1. **Run the PowerShell script:**
   ```powershell
   cd backend
   .\install_gtk.ps1
   ```
   
   This will:
   - Download GTK+ Runtime automatically
   - Guide you through installation
   - Help you add it to PATH

2. **Follow the installer prompts:**
   - ✅ **IMPORTANT**: Check "Add GTK+ to the system PATH"
   - Complete the installation

3. **Restart your terminal/IDE**

4. **Verify:**
   ```bash
   python backend\install_gtk_windows.py
   ```

### Option 2: Manual Installation

1. **Download GTK+ Runtime:**
   - Visit: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases/latest
   - Download: `gtk3-runtime-3.24.XX-win64.exe` (latest version)

2. **Install GTK+ Runtime:**
   - Run the downloaded installer
   - ✅ **CRITICAL**: Check "Add GTK+ to the system PATH for all users"
   - Complete installation

3. **Restart Everything:**
   - Close your terminal
   - Close VS Code/IDE
   - Reopen everything

4. **Test:**
   ```bash
   python -c "from weasyprint import HTML; print('Success!')"
   ```

### Option 3: Use Conda (If You Have Anaconda)

If you have Anaconda/Miniconda installed:

```bash
conda install -c conda-forge weasyprint
```

This installs GTK+ dependencies automatically.

### Option 4: Quick Test Without Installation

If you just want to test if it will work, you can manually add GTK+ to PATH temporarily:

1. Download and install GTK+ (from Option 2)
2. Find installation path (usually `C:\Program Files\GTK3-Runtime\bin`)
3. Add to PATH temporarily:
   ```powershell
   $env:PATH += ";C:\Program Files\GTK3-Runtime\bin"
   ```
4. Test in the same PowerShell session

## Verification Steps

After installation, verify with:

```bash
# Run diagnostic script
python backend\install_gtk_windows.py

# Or test directly
python -c "from weasyprint import HTML; HTML(string='<html><body><h1>Test</h1></body></html>').write_pdf('test.pdf'); print('Success!')"
```

## Still Not Working?

### Check 1: Is GTK+ in PATH?
```powershell
$env:PATH -split ';' | Select-String -Pattern "GTK"
```

If nothing appears, GTK+ is not in PATH.

### Check 2: Does the DLL exist?
```powershell
Test-Path "C:\Program Files\GTK3-Runtime\bin\libgobject-2.0-0.dll"
```

If `False`, GTK+ is not installed correctly.

### Check 3: Restart Required?
- Close ALL terminals
- Close VS Code/IDE
- Restart your computer (sometimes needed)
- Reopen everything

### Check 4: Architecture Match?
- Make sure you have 64-bit Python
- Make sure you installed 64-bit GTK+ Runtime
- Check: `python -c "import platform; print(platform.architecture())"`

## Alternative: Use Docker or WSL

If GTK+ installation is too problematic:

### Docker (Recommended for Production)
```dockerfile
FROM python:3.12
RUN apt-get update && apt-get install -y weasyprint
# ... rest of your Dockerfile
```

### WSL (Windows Subsystem for Linux)
```bash
# In WSL
sudo apt-get update
sudo apt-get install python3-weasyprint
```

## Need Immediate Solution?

If you need PDF generation working **right now** and GTK+ installation is blocking you, we can temporarily switch to `xhtml2pdf` (the original library) which doesn't require GTK+. However, WeasyPrint has better CSS support.

Let me know if you want to:
1. Continue with GTK+ installation (recommended)
2. Switch to xhtml2pdf temporarily
3. Use Docker/WSL instead

