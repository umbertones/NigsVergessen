@echo off
REM Build-Skript für Nigsvergessen DB Admin (Windows)
REM Erstellt ein Executable im dist/-Verzeichnis

@echo ==== Nigsvergessen DB Admin Build ====
@echo.

REM Überprüfe, ob PyInstaller installiert ist
where pyinstaller >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo Fehler: PyInstaller ist nicht installiert.
    echo Installiere mit: pip install pyinstaller
    pause
    exit /b 1
)

REM Überprüfe, ob die Spec-Datei existiert
if not exist "db_admin.spec" (
    echo Fehler: db_admin.spec nicht gefunden.
    pause
    exit /b 1
)

REM Überprüfe, ob db_admin.py existiert
if not exist "db_admin.py" (
    echo Fehler: db_admin.py nicht gefunden.
    pause
    exit /b 1
)

REM Überprüfe, ob positions.json existiert
if not exist "positions.json" (
    echo Warnung: positions.json nicht gefunden. Wird mit Standard-Positionen erstellt.
)

REM Überprüfe, ob .ht_cred.php existiert
if not exist ".ht_cred.php" (
    echo Warnung: .ht_cred.php nicht gefunden. Das Executable wird nicht funktionieren ohne Credentials!
)

REM Clean: Alte Builds entfernen
echo Bereinige alte Builds...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

REM Build mit PyInstaller
echo Starte Build mit PyInstaller...
pyinstaller db_admin.spec

REM Überprüfe, ob Build erfolgreich war
if exist "dist\db_admin.exe" (
    echo.
    echo ==== Build erfolgreich! ====
    echo Executable befindet sich in: %~dp0dist\n
    for %%F in ("dist\db_admin.exe") do set SIZE=%%~zF
    echo Dateigröße: %SIZE% Bytes
    echo.
    echo Verwende: dist\db_admin.exe
    pause
) else (
    echo.
    echo ==== Build fehlgeschlagen! ====
    pause
    exit /b 1
)
