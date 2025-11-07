
EspetaFlex PDV v3.2 - Installer Kit

OPÇÃO A) EXE Portátil (PyInstaller)
1) Copie a pasta "packaging" para dentro do projeto (onde está o main.py).
2) Execute: .\build_exe.bat
3) (Opcional) Crie o atalho de desktop:
   powershell -ExecutionPolicy Bypass -File .\create_shortcut.ps1 -ExePath ".\dist\EspetaFlexPDV.exe"

OPÇÃO B) Instalador (Inno Setup)
1) Compile primeiro o EXE (opção A, passo 2).
2) Abra packaging\EspetaFlexPDV.iss no Inno Setup.
3) Compile (gera EspetaFlexPDV_Setup_v3_2.exe) e instala com atalhos.
