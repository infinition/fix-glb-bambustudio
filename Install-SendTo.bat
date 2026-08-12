@echo off
:: ===========================================================================
::  Install-SendTo.bat
::  Installe Fix GLB for Bambu Studio dans AppData et ajoute l'option dans
::  le menu "Envoyer vers" (Send to) de Windows Explorer.
:: ===========================================================================

setlocal EnableExtensions
chcp 65001 >nul 2>&1
title Installation - Fix GLB for Bambu Studio

echo.
echo  ======================================================
echo   Installation de Fix GLB for Bambu Studio (SendTo)
echo  ======================================================
echo.

set "TARGET_DIR=%APPDATA%\FixGLBForBambu"
set "SCRIPT_SRC=%~dp0glb2bambu.py"
set "BAT_SRC=%~dp0Fix-GLB-for-Bambu.bat"

if not exist "%SCRIPT_SRC%" (
    echo  [X] glb2bambu.py introuvable dans %~dp0
    goto :error
)
if not exist "%BAT_SRC%" (
    echo  [X] Fix-GLB-for-Bambu.bat introuvable dans %~dp0
    goto :error
)

:: --- Verification / Installation de Python ----------------------------------
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (python --version >nul 2>&1 && set "PY=python")

if not defined PY (
    echo  [!] Python introuvable. Installation automatique via winget...
    echo.
    winget install --id Python.Python.3.11 --exact --source winget --accept-source-agreements --accept-package-agreements
    if errorlevel 1 (
        echo  [X] Winget a echoue. Telechargement automatique de Python...
        powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.8/python-3.11.8-amd64.exe' -OutFile '%TEMP%\python_installer.exe'; Start-Process -FilePath '%TEMP%\python_installer.exe' -ArgumentList '/quiet InstallAllUsers=0 PrependPath=1' -Wait"
    )
    py -3 --version >nul 2>&1 && set "PY=py -3"
    if not defined PY (python --version >nul 2>&1 && set "PY=python")
)

if not defined PY (
    echo  [X] Python n'a pas pu etre detecte. Veuillez installer Python manuellement depuis https://python.org
    goto :error
)

echo  [OK] Python detecte.
echo.

:: --- Installation des dependances Python (trimesh, numpy, pillow, scipy) ----
echo  Verification et installation des dependances (trimesh, numpy, pillow, scipy)...
%PY% -m pip install --quiet --upgrade trimesh numpy pillow scipy
if errorlevel 1 (
    echo  [X] Erreur lors de l'installation des modules Python via pip.
    goto :error
)
echo  [OK] Dependances Python installees.
echo.

:: --- Copie des fichiers dans AppData ----------------------------------------
echo  Creation du dossier d'installation :
echo  %TARGET_DIR%
echo.
if not exist "%TARGET_DIR%" mkdir "%TARGET_DIR%"

copy /Y "%SCRIPT_SRC%" "%TARGET_DIR%\glb2bambu.py" >nul
copy /Y "%BAT_SRC%" "%TARGET_DIR%\Fix-GLB-for-Bambu.bat" >nul
echo  [OK] Fichiers copies dans AppData.
echo.

:: --- Creation du raccourci SendTo via PowerShell -----------------------------
echo  Ajout au menu "Envoyer vers" (SendTo)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$sendTo = [Environment]::GetFolderPath('SendTo'); $shortcutPath = Join-Path $sendTo 'Fix GLB for Bambu Studio.lnk'; $ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut($shortcutPath); $sc.TargetPath = '%TARGET_DIR%\Fix-GLB-for-Bambu.bat'; $sc.WorkingDirectory = '%TARGET_DIR%'; $sc.Description = 'Fix GLB for Bambu Studio / Orca / PrusaSlicer'; $sc.Save()"

if errorlevel 1 (
    echo  [X] Erreur lors de la creation du raccourci SendTo.
    goto :error
)

echo.
echo  ======================================================
echo   Installation reussie !
echo  ======================================================
echo.
echo  Pour corriger un fichier .glb :
echo  Fais un clic droit sur n'importe quel fichier .glb
echo  -^> Envoyer vers (Send to)
echo  -^> Fix GLB for Bambu Studio
echo.
goto :end

:error
echo.
echo  ======================================================
echo   Une erreur s'est produite durant l'installation.
echo  ======================================================

:end
echo.
pause
endlocal
