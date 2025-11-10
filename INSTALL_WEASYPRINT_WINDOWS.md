# Installing WeasyPrint on Windows

WeasyPrint requires GTK+ runtime libraries on Windows. Here are the installation steps:

## Method 1: Using GTK+ Runtime (Recommended)

### Step 1: Install GTK+ Runtime

1. Download GTK+ Runtime from: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases
   
   Or use the direct download link for the latest version:
   - Go to: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases/latest
   - Download the installer (e.g., `gtk3-runtime-3.24.XXX-202X-XX-XX-ts-win64.exe`)

2. Run the installer and follow the installation wizard
3. Make sure to add GTK+ to your system PATH during installation (or manually add it)

### Step 2: Install WeasyPrint Python Package

```bash
pip install weasyprint
```

### Step 3: Verify Installation

```python
python -c "from weasyprint import HTML; print('WeasyPrint installed successfully!')"
```

## Method 2: Using Conda (Alternative)

If you're using Conda, you can install WeasyPrint with all dependencies:

```bash
conda install -c conda-forge weasyprint
```

## Method 3: Using Pre-built Binaries (Easiest)

Some users have had success with pre-built wheels that include dependencies. You can try:

```bash
pip install weasyprint --no-cache-dir
```

## Troubleshooting

### Error: "cannot load library 'libgobject-2.0-0'"

This means GTK+ is not installed or not in your PATH. Solutions:

1. **Check if GTK+ is installed:**
   - Look for GTK+ in `C:\Program Files\GTK3-Runtime` or `C:\GTK`
   - Check if `bin` folder exists with `libgobject-2.0-0.dll`

2. **Add GTK+ to PATH:**
   - Add `C:\Program Files\GTK3-Runtime\bin` (or your GTK+ installation path) to system PATH
   - Restart your terminal/IDE after adding to PATH

3. **Verify PATH:**
   ```bash
   echo $env:PATH  # PowerShell
   # or
   echo %PATH%     # CMD
   ```

### Error: "DLL load failed"

1. Make sure you've installed the correct architecture (32-bit vs 64-bit)
2. Install Visual C++ Redistributables if missing
3. Try installing GTK+ Runtime in a different location and update PATH

### Alternative: Use WSL (Windows Subsystem for Linux)

If GTK+ installation is problematic, you can use WSL:

```bash
# In WSL
sudo apt-get update
sudo apt-get install python3-weasyprint
# or
pip install weasyprint
```

## Testing After Installation

Create a test script:

```python
from weasyprint import HTML

html_content = """
<html>
<body>
    <h1>Test PDF</h1>
    <p>If you can see this, WeasyPrint is working!</p>
</body>
</html>
"""

HTML(string=html_content).write_pdf('test.pdf')
print("PDF generated successfully!")
```

Run it:
```bash
python test_weasyprint.py
```

If successful, you should see a `test.pdf` file created.

## Notes

- WeasyPrint works best on Linux, but can work on Windows with proper GTK+ installation
- The GTK+ runtime is large (~100MB) but only needs to be installed once
- After installation, restart your Python environment/IDE
- For production deployments on Windows, consider using Docker or WSL
