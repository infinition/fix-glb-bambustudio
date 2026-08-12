@echo off
:: ===========================================================================
::  Fix-GLB-for-Bambu.bat - v1.2
::  Reecrit les .glb en version lisible par Bambu Studio / Orca / PrusaSlicer.
:: ===========================================================================

setlocal EnableExtensions
chcp 65001 >nul 2>&1
title Fix GLB for Bambu Studio

set "TARGET_HEIGHT=150"
set "NO_BACKUP=0"
set "SCRIPT=%~dp0glb2bambu.py"

echo.
echo  ==========================================
echo   GLB -^> Bambu Studio (Correction GLB)
echo  ==========================================
echo.

if not exist "%SCRIPT%" (
    echo  [X] glb2bambu.py introuvable dans :
    echo      %~dp0
    goto :end
)

:: --- Detection de Python ----------------------------------------------------
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (python --version >nul 2>&1 && set "PY=python")

if not defined PY (
    echo  [!] Python n'est pas installe sur ce systeme.
    echo  Tentative d'installation automatique via winget...
    echo.
    winget install --id Python.Python.3.11 --exact --source winget --accept-source-agreements --accept-package-agreements
    if errorlevel 1 (
        echo  [X] Impossible d'installer Python automatiquement.
        echo      Veuillez installer Python 3 depuis https://www.python.org/downloads/
        goto :end
    )
    py -3 --version >nul 2>&1 && set "PY=py -3"
    if not defined PY (python --version >nul 2>&1 && set "PY=python")
)

if not defined PY (
    echo  [X] Veuillez redemarrer votre session apres l'installation de Python.
    goto :end
)

:: --- Verification / Installation des dependances (scipy inclus) --------------
%PY% -c "import trimesh, numpy, PIL, scipy" >nul 2>&1
if errorlevel 1 (
    echo  Installation des dependances (trimesh, numpy, pillow, scipy)...
    echo.
    %PY% -m pip install --quiet --upgrade trimesh numpy pillow scipy
    if errorlevel 1 (
        echo.
        echo  [X] Echec de l'installation des dependances pip.
        goto :end
    )
    echo  Dependances OK.
    echo.
)

:: --- Aucun fichier transmis -------------------------------------------------
if "%~1"=="" (
    echo  Aucun fichier transmis.
    echo.
    echo  Utilisation : Glissez-deposez des fichiers .glb sur ce fichier .bat,
    echo                ou utilisez le menu "Envoyer vers" (Send to).
    goto :end
)

:: --- Collecte des fichiers .glb ---------------------------------------------
set "FILES="
set "SKIPPED=0"

:parse
if "%~1"=="" goto run
if /I "%~x1"==".glb" (
    set "FILES=%FILES% "%~f1""
) else (
    echo  [-] Ignore (pas un .glb) : %~nx1
    set /a SKIPPED+=1
)
shift
goto parse

:run
if not defined FILES (
    echo.
    echo  Aucun fichier .glb valide a traiter.
    goto :end
)

set "OPTS=--inplace --height %TARGET_HEIGHT%"
if "%NO_BACKUP%"=="1" set "OPTS=%OPTS% --no-backup"

%PY% "%SCRIPT%" %FILES% %OPTS%
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
    echo  ==========================================
    echo   Termine ! Tu peux ouvrir le .glb dans Bambu Studio.
    echo  ==========================================
) else (
    echo  ==========================================
    echo   Termine avec des avertissements ou erreurs.
    echo  ==========================================
)

:end
echo.
pause
endlocal
