"""
Script to help install and verify GTK+ for WeasyPrint on Windows
"""
import os
import sys
import subprocess
import platform

def check_gtk_installation():
    """Check if GTK+ is installed and in PATH"""
    print("Checking for GTK+ installation...")
    
    # Common GTK+ installation paths on Windows
    gtk_paths = [
        r"C:\Program Files\GTK3-Runtime\bin",
        r"C:\GTK3-Runtime\bin",
        r"C:\GTK\bin",
        r"C:\Program Files (x86)\GTK3-Runtime\bin",
    ]
    
    # Check PATH environment variable
    path_env = os.environ.get('PATH', '')
    gtk_found = False
    gtk_path = None
    
    # Check if any GTK path is in PATH
    for path in gtk_paths:
        if path in path_env:
            if os.path.exists(path):
                gtk_found = True
                gtk_path = path
                print(f"[OK] Found GTK+ in PATH: {path}")
                break
    
    # Check if GTK+ exists in common locations
    if not gtk_found:
        for path in gtk_paths:
            if os.path.exists(path):
                gtk_found = True
                gtk_path = path
                print(f"[OK] Found GTK+ at: {path}")
                print(f"  [WARNING] GTK+ is not in your PATH!")
                print(f"  Add this to your PATH: {path}")
                break
    
    if not gtk_found:
        print("[ERROR] GTK+ not found!")
        return False, None
    
    # Check for required DLL
    libgobject = os.path.join(gtk_path, "libgobject-2.0-0.dll")
    if os.path.exists(libgobject):
        print(f"[OK] Found libgobject-2.0-0.dll")
        return True, gtk_path
    else:
        print(f"[ERROR] libgobject-2.0-0.dll not found in {gtk_path}")
        return False, gtk_path

def test_weasyprint():
    """Test if WeasyPrint can be imported and used"""
    print("\nTesting WeasyPrint...")
    try:
        from weasyprint import HTML
        print("[OK] WeasyPrint imported successfully")
        
        # Try to create a simple PDF
        html_content = "<html><body><h1>Test</h1></body></html>"
        try:
            HTML(string=html_content).write_pdf("test_weasyprint.pdf")
            print("[OK] PDF generation test successful!")
            if os.path.exists("test_weasyprint.pdf"):
                os.remove("test_weasyprint.pdf")
                print("[OK] Test PDF file created and cleaned up")
            return True
        except Exception as e:
            print(f"[ERROR] PDF generation failed: {e}")
            return False
    except ImportError as e:
        print(f"[ERROR] WeasyPrint import failed: {e}")
        print("  Install WeasyPrint with: pip install weasyprint")
        return False
    except Exception as e:
        print(f"[ERROR] Error: {e}")
        return False

def main():
    print("=" * 60)
    print("WeasyPrint GTK+ Installation Checker for Windows")
    print("=" * 60)
    print(f"Python version: {sys.version}")
    print(f"Platform: {platform.system()} {platform.release()}")
    print()
    
    # Check GTK+
    gtk_ok, gtk_path = check_gtk_installation()
    
    if not gtk_ok:
        print("\n" + "=" * 60)
        print("GTK+ INSTALLATION REQUIRED")
        print("=" * 60)
        print("\nPlease install GTK+ Runtime:")
        print("1. Download from: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases")
        print("2. Install the latest GTK3-Runtime installer")
        print("3. Make sure to add GTK+ to PATH during installation")
        print("4. Restart your terminal/IDE after installation")
        if gtk_path:
            print(f"\nOr manually add to PATH: {gtk_path}")
        return
    
    # Test WeasyPrint
    print("\n" + "=" * 60)
    weasyprint_ok = test_weasyprint()
    
    print("\n" + "=" * 60)
    if weasyprint_ok:
        print("[SUCCESS] WeasyPrint is ready to use")
    else:
        print("[ERROR] WeasyPrint is not working properly")
        print("\nTroubleshooting:")
        print("1. Make sure GTK+ is in your PATH")
        print("2. Restart your terminal/IDE")
        print("3. Reinstall WeasyPrint: pip install --upgrade --force-reinstall weasyprint")
    print("=" * 60)

if __name__ == "__main__":
    main()

