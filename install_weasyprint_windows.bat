@echo off
echo ========================================
echo WeasyPrint Installation Guide for Windows
echo ========================================
echo.

echo Step 1: Installing WeasyPrint Python package...
pip install weasyprint
echo.

echo Step 2: GTK+ Runtime Installation Required
echo.
echo WeasyPrint requires GTK+ runtime libraries on Windows.
echo.
echo Please download and install GTK+ Runtime from:
echo https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases
echo.
echo Installation steps:
echo 1. Download the latest GTK3-Runtime installer (win64)
echo 2. Run the installer
echo 3. Make sure to check "Add to PATH" during installation
echo 4. Restart your terminal/IDE after installation
echo.
echo Step 3: Verify installation
echo Run: python install_gtk_windows.py
echo.
echo ========================================
pause

