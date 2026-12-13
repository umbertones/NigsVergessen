#!/bin/bash

# Build-Skript für Nigsvergessen DB Admin
# Erstellt ein Executable im dist/-Verzeichnis

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=== Nigsvergessen DB Admin Build ==="
echo "Aktuelles Verzeichnis: $SCRIPT_DIR"
echo ""

# Überprüfe, ob PyInstaller installiert ist
if ! command -v pyinstaller &> /dev/null; then
    echo "Fehler: PyInstaller ist nicht installiert."
    echo "Installiere mit: pip install pyinstaller"
    exit 1
fi

# Überprüfe, ob die Spec-Datei existiert
if [ ! -f "db_admin.spec" ]; then
    echo "Fehler: db_admin.spec nicht gefunden."
    exit 1
fi

# Überprüfe, ob db_admin.py existiert
if [ ! -f "db_admin.py" ]; then
    echo "Fehler: db_admin.py nicht gefunden."
    exit 1
fi

# Überprüfe, ob positions.json existiert
if [ ! -f "positions.json" ]; then
    echo "Warnung: positions.json nicht gefunden. Wird mit Standard-Positionen erstellt."
fi

# Überprüfe, ob .ht_cred.php existiert
if [ ! -f ".ht_cred.php" ]; then
    echo "Warnung: .ht_cred.php nicht gefunden. Das Executable wird nicht funktionieren ohne Credentials!"
fi

# Clean: Alte Builds entfernen
echo "Bereinige alte Builds..."
rm -rf build/ dist/

# Build mit PyInstaller
echo "Starte Build mit PyInstaller..."
pyinstaller db_admin.spec

# Überprüfe, ob Build erfolgreich war
if [ -f "dist/db_admin" ] || [ -f "dist/db_admin.exe" ]; then
    echo ""
    echo "=== Build erfolgreich! ==="
    echo "Executable befindet sich in: $SCRIPT_DIR/dist/"
    
    # Dateigröße anzeigen
    if [ -f "dist/db_admin" ]; then
        SIZE=$(du -h "dist/db_admin" | cut -f1)
        echo "Dateigröße: $SIZE"
    elif [ -f "dist/db_admin.exe" ]; then
        SIZE=$(du -h "dist/db_admin.exe" | cut -f1)
        echo "Dateigröße: $SIZE"
    fi
    
    echo ""
    echo "Verwende: ./dist/db_admin (Linux/Mac) oder dist\db_admin.exe (Windows)"
else
    echo ""
    echo "=== Build fehlgeschlagen! ==="
    exit 1
fi
