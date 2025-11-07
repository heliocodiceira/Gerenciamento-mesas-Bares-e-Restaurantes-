@echo off
setlocal
if "%~1"=="" (
  set SRC=main.py
) else (
  set SRC=%~1
)
where pyinstaller >nul 2>&1
if errorlevel 1 (
  echo Installing PyInstaller...
  python -m pip install --upgrade pip
  pip install pyinstaller
)
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist EspetaFlexPDV.spec del /q EspetaFlexPDV.spec
pyinstaller --noconsole --onefile --name "EspetaFlexPDV" --icon ".\packaging\icon.ico" %SRC%
echo Output: .\dist\EspetaFlexPDV.exe
pause
