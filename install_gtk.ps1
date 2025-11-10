# PowerShell script to help install GTK+ for WeasyPrint on Windows
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "GTK+ Installation Helper for WeasyPrint" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if running as Administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-Host "[WARNING] Not running as Administrator" -ForegroundColor Yellow
    Write-Host "Some operations may require admin rights" -ForegroundColor Yellow
    Write-Host ""
}

# GTK+ download URL (latest stable release)
$gtkUrl = "https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases/download/3.24.31/gtk3-runtime-3.24.31-2022-01-10-ts-win64.exe"
$downloadPath = "$env:TEMP\gtk3-runtime-installer.exe"

Write-Host "Step 1: Downloading GTK+ Runtime..." -ForegroundColor Green
Write-Host "URL: $gtkUrl" -ForegroundColor Gray
Write-Host ""

try {
    # Download GTK+ installer
    Write-Host "Downloading installer (this may take a few minutes)..." -ForegroundColor Yellow
    Invoke-WebRequest -Uri $gtkUrl -OutFile $downloadPath -UseBasicParsing
    Write-Host "[OK] Download complete!" -ForegroundColor Green
    Write-Host ""
    
    Write-Host "Step 2: Installation Instructions" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "1. The GTK+ installer will now open" -ForegroundColor White
    Write-Host "2. Follow the installation wizard" -ForegroundColor White
    Write-Host "3. IMPORTANT: Check 'Add GTK+ to the system PATH'" -ForegroundColor Yellow
    Write-Host "4. Complete the installation" -ForegroundColor White
    Write-Host "5. Restart your terminal/IDE after installation" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Press any key to start the installer..." -ForegroundColor Cyan
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    
    # Start the installer
    Start-Process -FilePath $downloadPath -Wait
    
    Write-Host ""
    Write-Host "Step 3: Verify Installation" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "After installation, restart your terminal and run:" -ForegroundColor White
    Write-Host "  python backend\install_gtk_windows.py" -ForegroundColor Cyan
    Write-Host ""
    
} catch {
    Write-Host "[ERROR] Failed to download GTK+ installer" -ForegroundColor Red
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host ""
    Write-Host "Manual Installation:" -ForegroundColor Yellow
    Write-Host "1. Visit: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases" -ForegroundColor White
    Write-Host "2. Download the latest gtk3-runtime installer" -ForegroundColor White
    Write-Host "3. Run the installer and add GTK+ to PATH" -ForegroundColor White
    Write-Host "4. Restart your terminal/IDE" -ForegroundColor White
}

Write-Host "Press any key to exit..." -ForegroundColor Cyan
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

