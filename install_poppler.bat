@echo off
set POPPLER_ZIP="C:\poppler-windows.zip"
set POPPLER_DIR="C:\Program Files\poppler"

:: Download poppler
echo Downloading poppler...
powershell -Command "Invoke-WebRequest -Uri 'https://github.com/oschwartz106/POPPLER-windows/releases/download/24.08.0/poppler-24.08.0-windows-x86_64.zip' -OutFile '%POPPLER_ZIP%'"

:: Extract
echo Extracting poppler...
mkdir %POPPLER_DIR%
powershell -Command "Expand-Archive -Path '%POPPLER_ZIP%' -DestinationPath '%POPPLER_DIR%'"

:: Verify
echo Verifying poppler...
pdftoppm --version

echo Done.
pause