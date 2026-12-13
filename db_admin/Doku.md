# Nigsvergessen DB Admin - Dokumentation

> **Datenbank-Administrations-Tool für die Nigsvergessen Einkaufsliste**
> Version: 1.4 | Letzte Aktualisierung: 22.09.2026

---

## Inhaltsverzeichnis

1. [Übersicht](#übersicht)
2. [Architektur](#architektur)
3. [Voraussetzungen](#voraussetzungen)
4. [Installation & Konfiguration](#installation--konfiguration)
5. [Hauptklassen und Methoden](#hauptklassen-und-methoden)
6. [Datenbank-Struktur](#datenbank-struktur)
7. [Benutzeroberfläche](#benutzeroberfläche)
8. [Funktionen im Detail](#funktionen-im-detail)
9. [Fehlerbehebung](#fehlerbehebung)
10. [Sicherheitshinweise](#sicherheitshinweise)

---

## Übersicht

Das **Nigsvergessen DB Admin** ist ein Python-basiertes GUI-Tool zur Verwaltung der Einkaufslisten-Datenbank "Nigsvergessen". Es bietet eine Benutzeroberfläche für:

- Anzeige aller Datenbankeinträge
- Volltextsuche in Item-Titeln
- Markieren und Bearbeiten mehrerer Items
- Zusammenführen (Merge) von doppelten Einträgen
- Umbenennen, Löschen und Bearbeiten von Items
- Filterung nach doppelten Einträgen (mit intelligenter Titel-Normalisierung)
- Verwaltung von Positionen und Aktiv-Status
- Direkte Bearbeitung von Positionen per Doppelklick
- Position zuweisen mit interaktivem Dialog und Positionsnamen

## Changelog

### Version 1.3 (22.09.2026)
- **Performance-Optimierung:** Positionszuweisung im Detailfenster
  - Direkte Aktualisierung von `self.all_items` statt komplettem Neuaden der Datenbank
  - Sofortige Dialog-Aktualisierung nach Zuweisung/Entfernung
- **UI-Verbesserungen:**
  - Dialoge "Position zuweisen" und Detailfenster haben feste Größe zur Anzeige aller 21 Einträge
  - Detailfenster: 800x700 Pixel, Position zuweisen: 600x500 Pixel
  - Mausrad-Scrolling funktioniert jetzt zuverlässig in allen Canvas-basierten Dialogen
  - Direct Canvas-Binding mit Event-Propagation-Block (`return "break"`)
- **Click-Optimierung:** Doppelklick auf Tabelle öffnet Schnellauswahl-Dialog
  - Alle 21 Positionen als Buttons in 2 Spalten
  - Einzelklick oder Doppelklick auf Position weist sie direkt zu
  - Aktuelle Position ist fett und blau markiert
  - Sofortige Zuweisung ohne zusätzliche Speicher-Bestätigung
- **Neue Funktion:** Position zuweisen mit JSON-basierter Positionsverwaltung
  - `positions.json` Datei mit 21 Positions-Einträgen (ID + Name)
  - Button "Position zuweisen" für interaktive Positionszuweisung
  - Detailfenster mit Filtermodi (aktuelle Position / Null-Einträge / Alle Einträge)
  - Rotes Kreuz (✗) zum Entfernen von Positionen, grüner + (➕) zum Zuweisen
  - Live-Filter in allen Ansichten
- **Verbesserung:** Positionsnamen in allen Dialogen und der Haupttabelle
  - Comboboxen zeigen "ID - Name" statt nur Nummern
  - Positionsspalte in Haupttabelle zeigt "ID - Name"
- **Verbesserung:** Alle Comboboxen für Positionsauswahl zeigen alle 21 Einträge im Dropdown (height=21)

### Version 1.1 (22.06.2026)
- **Neue Funktion:** Intelligenter Doppelfilter mit Titel-Normalisierung (`_normalize_title()`)
  - Entfernt Sonderzeichen und Leerzeichen für bessere Duplikaterkennung
  - Findet z.B. "Milch 1,5%" und "Milch15%" als Duplikate
- **Neue Funktion:** Doppelklick auf Position-Spalte öffnet direkten Bearbeitungsdialog (`_edit_position()`)
- **Verbesserung:** Doppelfilter zeigt jetzt normalisierte Titel an
- **Bugfix:** Bessere Behandlung von NULL-Werten in Sortierung und Anzeige

---

## Architektur

```
┌─────────────────────────────────────────────────────────────┐
│                        DBAdmin (Hauptklasse)                   │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌───────────────────────┐ │
│  │  GUI Layer  │  │ DB Connection│  │  Business Logic        │ │
│  │ (Tkinter)   │◄─►│ (MySQL)     │◄─►│ (Datenverarbeitung)    │ │
│  └─────────────┘  └─────────────┘  └───────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                     MySQL Datenbank                            │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ Tabelle: Einkaufsliste (konfigurierbar via .ht_cred.php) │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## Voraussetzungen

### Software
- **Python 3.6+**
- **MySQL Server 5.7+** (oder MariaDB)
- **Python-Pakete:**
  ```bash
  pip install mysql-connector-python tkinter
  ```

### Datenbank
- Eine bestehende MySQL-Datenbank mit der Einkaufslistentabelle
- Ein MySQL-Benutzer mit Lese-/Schreibrechten

---

## Installation & Konfiguration

### 1. Dateistruktur
```
nigs_db_admin/
├── db_admin.py          # Hauptanwendung
├── db_admin.spec        # PyInstaller-Konfiguration
├── .ht_cred.php         # Datenbank-Credentials (wird eingelesen)
├── positions.json       # Positionsdefinitionen (21 Einträge mit ID und Name)
├── build.sh             # Build-Skript für Linux/Mac
├── build.bat            # Build-Skript für Windows
├── build/               # Build-Verzeichnis (PyInstaller)
└── dist/                # Kompilierte Binaries
```

### 2. Credentials konfigurieren

Die Datei **`.ht_cred.php`** muss folgende Variablen enthalten:

```php
<?php
$dbserver = 'DEIN_DB_HOST';      // z.B. 'localhost' oder '192.168.1.100'
$database = 'DEIN_DB_NAME';      // Datenbankname
$table    = 'DEIN_TABELLENNAME'; // Tabellenname (Standard: 'Einkaufsliste')
$user     = 'DEIN_BENUTZERNAME';  // MySQL-Benutzer
$pw       = 'DEIN_PASSWORT';     // MySQL-Passwort
?>
```

**Wichtig:**
- Die Datei muss lesbar sein (`chmod 600 .ht_cred.php`)
- Der Pfad ist hartkodiert in `_read_php_credentials()`
- Für Remote-Zugriff: MySQL-Benutzer muss für die Client-IP freigeschaltet sein

### 3. Positionen konfigurieren (optional)

Die Datei **`positions.json`** definiert die 21 Positionen im Laden mit Namen.

**Standardformat:**
```json
{
  "positions": [
    {"id": 1, "name": "Position 1"},
    {"id": 2, "name": "Position 2"},
    ...
    {"id": 21, "name": "Position 21"}
  ]
}
```

**Anpassung:**
- Die `name`-Felder können frei editiert werden (z.B. "Obst & Gemüse", "Milchprodukte", etc.)
- Die `id`-Felder müssen unique sein und im Bereich 1-21 liegen
- Falls die Datei fehlt oder ungültig ist, werden Standard-Positionen erstellt
- Änderungen an der Datei werden beim nächsten Start geladen

### 3. Ausführen

```bash
# Direkt ausführen
python3 db_admin.py

# Oder als Executable (nach Build)
./dist/db_admin          # Linux/Mac
.\dist\db_admin.exe     # Windows
```

### 4. Kompilieren (optional)

**Empfohlene Methode: Build-Skript verwenden**

```bash
# PyInstaller installieren
pip install pyinstaller

# Build-Skript ausführen (Linux/Mac)
./build.sh

# Build-Skript ausführen (Windows)
double-click build.bat
```

**Manueller Build:**
```bash
# Verwende die Spec-Datei (enthält bereits onefile und windowed Einstellungen)
pyinstaller db_admin.spec

# Oder direkt ohne Spec-Datei:
pyinstaller --onefile --windowed db_admin.py
```

**Build-Skript-Funktionen:**
- Überprüft, ob PyInstaller installiert ist
- Überprüft, ob alle benötigten Dateien existieren
- Bereinigt alte Builds (build/ und dist/ Verzeichnisse)
- Erstellt Executable mit `--onefile --windowed` Optionen
- Zeigt Dateigröße nach erfolgreichem Build an
- Warnungen, falls .ht_cred.php oder positions.json fehlen

**Hinweis für PyInstaller:**
- Die `db_admin.spec` Datei enthält `datas=[('positions.json', '.'), ('.ht_cred.php', '.')]` um diese Dateien in das Executable einzubetten
- Der Code verwendet `get_resource_path()` um Dateien sowohl bei normaler Ausführung als auch bei `--onefile` zu finden

**Ressourcen-Verwaltung:**
Die Funktion `get_resource_path(relative_path)` ermöglichst den Zugriff auf eingebettete Dateien:
- Bei normaler Ausführung: Sucht im Skript-Verzeichnis
- Bei PyInstaller `--onefile`: Sucht in `sys._MEIPASS` (temporäres Extraktionsverzeichnis)

Verwendete Dateien:
- `.ht_cred.php` - Datenbank-Credentials
- `positions.json` - Positionsdefinitionen

---

## Hauptklassen und Methoden

### Klasse: `DBAdmin`

Die zentrale Klasse, die GUI, Datenbankverbindung und Business-Logik vereint.

#### Attribute

| Attribut | Typ | Beschreibung |
|----------|-----|--------------|
| `root` | `tk.Tk` | Hauptfenster-Objekt |
| `credentials` | `dict` | Datenbank-Zugangsdaten |
| `conn` | `mysql.connector.connection` | MySQL-Verbindung |
| `cursor` | `mysql.connector.cursor` | MySQL-Cursor (Dictionary-Modus) |
| `selected_ids` | `set` | IDs der aktuell markierten Items |
| `all_items` | `list` | Alle geladenen Datenbankeinträge |
| `filtered_items` | `list` | Gefilterte/geladene Items für die Anzeige |
| `sort_column` | `str` | Aktuelle Sortierspalte |
| `sort_order` | `str` | Sortierrichtung (`ASC`/`DESC`) |
| `positions` | `list` | Positionsdaten aus `positions.json` (ID + Name) |

---

## Datenbank-Struktur

Die Anwendung erwartet eine Tabelle mit folgender Struktur:

| Spalte | Typ | Beschreibung |
|--------|-----|--------------|
| `id` | INT (Primary Key) | Eindeutige ID |
| `Titel` | VARCHAR | Name des Items |
| `Menge` | VARCHAR | Menge (z.B. "2 Stück") |
| `Aktiv` | INT/TINYINT | Status (1-3) |
| `LastUsed` | DATE | Letztes Einkaufsdatum |
| `Wieoft` | INT | Anzahl (Häufigkeit) |
| `woimladen` | INT | Position im Laden (1-21) |

**Hinweis:** Die Tabellen- und Spaltennamen werden aus `.ht_cred.php` gelesen.

---

## Benutzeroberfläche

### Hauptfenster

```
┌─────────────────────────────────────────────────────────────────┐
│  Nigsvergessen DB Admin                                    [X]   │
├─────────────────────────────────────────────────────────────────┤
│ Suche (Subtext): [________________] [Suche] [Zurücksetzen]       │
├─────────────────────────────────────────────────────────────────┤
│ ID  │ Titel          │ Anzahl │ Letzter Einkauf │ Menge │ Status │ Pos│ │
│─────│────────────────│────────│─────────────────│───────│────────│────│
│ 1   │ Milch          │ 5      │ 2025-05-20      │ 1L    │ Aktiv  │ 3  │
│ 2   │ Eier           │ 12     │ 2025-05-18      │ 10    │ Aktiv  │ 2  │
│ 3   │ Brot           │ 2      │ 2025-05-22      │ 1     │ Inaktiv│    │
│─────│────────────────│────────│─────────────────│───────│────────│────│
│                                                             ↓↑  │
├─────────────────────────────────────────────────────────────────┤
│ [Merge markierte Items] [Markierte löschen] [Item umbenennen]      │
│ [Doppelfilter] [Setze Position] [Aktiv ändern]          [Aktualisieren]│
├─────────────────────────────────────────────────────────────────┤
│ 3 Item(s) markiert                                                │
└─────────────────────────────────────────────────────────────────┘
```

### Spalten

| Spalte | Beschreibung | Sortierbar | Bearbeitbar |
|--------|--------------|------------|--------------|
| **ID** | Eindeutige Identifikationsnummer | ✅ Ja | ❌ Nein |
| **Titel** | Name des Einkaufsitems | ✅ Ja | ✅ Ja (Doppelklick) |
| **Anzahl** | Häufigkeitszähler (Wieoft) | ✅ Ja | ❌ Nein |
| **Letzter Einkauf** | Datum des letzten Einkaufs | ✅ Ja | ❌ Nein |
| **Menge** | Menge (z.B. "2 Stück", "500g") | ✅ Ja | ❌ Nein |
| **Status** | Aktiv/Inaktiv (1-3 = Aktiv, 0 = Inaktiv) | ✅ Ja | ✅ Ja |
| **Position** | Position im Laden (1-21, angezeigt als "ID - Name" aus positions.json) | ✅ Ja | ✅ Ja (Doppelklick) |

---

## Funktionen im Detail

### 1. Datenbank-Verbindung (`_connect_db()`)

**Zweck:** Stellt Verbindung zur MySQL-Datenbank her

**Ablauf:**
1. Liest Credentials aus `.ht_cred.php` (via `_read_php_credentials()`)
2. Erstellt Verbindung mit `mysql.connector.connect()`
3. Aktiviert Dictionary-Cursor für Named-Parameter

**Parameter:** Keine

**Rückgabe:** Keine (setzt `self.conn` und `self.cursor`)

**Fehlerbehandlung:**
- Zeigt Fehlermeldung an
- Beendet Anwendung bei Verbindungsfehler

---

### 2. Credentials einlesen (`_read_php_credentials()`)

**Zweck:** Extrahiere Datenbank-Zugangsdaten aus PHP-Konfigurationsdatei

**Ablauf:**
1. Öffnet `.ht_cred.php` (Pfad: `/home/uwe/Dokumente/programming/nigs_db_admin/.ht_cred.php`)
2. Parsed PHP-Variablen mit Regex:
   - `$dbserver` → `host`
   - `$database` → `database`
   - `$table` → `table`
   - `$user` → `user`
   - `$pw` → `password`

**Rückgabe:** `dict` mit allen Credentials

**Regex-Pattern:**
```python
r"\$dbserver\s*=\s*'([^']+)'"  # Sucht $dbserver = 'WERT'
```

---

### 3. Daten laden (`load_data(filter_text="")`)

**Zweck:** Lädt alle Einträge aus der Datenbank

**SQL-Query:**
```sql
SELECT id, Titel, Menge, Aktiv, LastUsed, Wieoft, woimladen 
FROM {table} 
ORDER BY Titel ASC
```

**Parameter:**
- `filter_text` (str, optional): Suchtext für Filterung

**Ablauf:**
1. Führt SQL-Query aus
2. Speichert Ergebnisse in `self.all_items`
3. Ruft `_filter_and_sort_data()` auf

---

### 4. Filtern und Sortieren (`_filter_and_sort_data(filter_text="")`)

**Zweck:** Wendet Filter und Sortierung auf die geladenen Daten an

**Ablauf:**
1. **Filterung:** Falls `filter_text` nicht leer, filtert Items deren Titel den Text enthält (case-insensitive)
2. **Sortierung:** Ruft `_sort_items()` auf
3. **Update:** Ruft `_update_table()` auf, um die GUI zu aktualisieren

**Filter-Logik:**
```python
filtered = [item for item in self.all_items 
            if filter_text.lower() in item['Titel'].lower()]
```

---

### 5. Sortieren (`_sort_items(items)`)

**Zweck:** Sortiert Items nach aktueller Spalte und Richtung

**Spalten-Mapping:**
```python
col_map = {
    'id': 'id',
    'Titel': 'Titel',
    'Anzahl': 'Wieoft',
    'Letzter Einkauf': 'LastUsed',
    'Menge': 'Menge',
    'Status': 'Aktiv',
    'Position': 'woimladen'
}
```

**Spezialbehandlungen:**
- **Aktiv:** Standard-Sortierung
- **LastUsed (Datum):** `NULL`-Werte werden als `'0000-00-00'` behandelt
- **woimladen (Position):** `NULL`-Werte werden als `0` behandelt
- **Standard:** `NULL`-Werte werden als leere Strings behandelt

**Rückgabe:** Sortierte Liste der Items

---

### 6. GUI Erstellen (`_create_widgets()`)

**Zweck:** Baut die gesamte Benutzeroberfläche auf

**Komponenten:**

#### Suchbereich
- **Label:** "Suche (Subtext):"
- **Entry:** Suchfeld mit KeyRelease-Binding für Live-Suche
- **Buttons:**
  - `Suche`: Manuelles Auslösen der Suche
  - `Zurücksetzen`: Löscht Suchfeld

#### Tabellenbereich (Treeview)
- **Spalten:** ID, Titel, Anzahl, Letzter Einkauf, Menge, Status, Position
- **Features:**
  - Multi-Select (`selectmode='extended'`)
  - Vertikale Scrollbar
  - Klickbare Spaltenüberschriften für Sortierung
  - Doppelklick auf beliebige Zelle öffnet Schnellauswahl-Dialog für Position
- **Sortierindikatoren:** Pfeile (↑/↓) in Spaltenüberschriften

#### Button-Bereich
| Button | Funktion | Aktiv wenn |
|--------|----------|------------|
| Merge markierte Items | `_merge_items()` | ≥2 Items markiert |
| Markierte löschen | `_delete_items()` | ≥1 Item markiert |
| Item umbenennen | `_rename_item()` | =1 Item markiert |
| Doppelfilter | `_show_duplicates()` | Immer |
| Setze Position | `_set_position()` | ≥1 Item markiert |
| Aktiv ändern | `_set_aktiv()` | ≥1 Item markiert |
| Multipositionsbearbeitung | `_show_position_assignment_dialog()` | Immer |
| Aktualisieren | `_refresh_data()` | Immer |

**Hinweis:** Doppelklick auf eine beliebige Zelle in der Tabelle öffnet den Schnellauswahl-Dialog (`_show_quick_position_dialog()`) für dieses Item. Dieser zeigt alle 21 Positionen als Buttons in 2 Spalten, die per Klick direkt zugewiesen werden können. Die aktuelle Position ist fett und blau markiert.

#### Statuszeile
- Zeigt aktuelle Informationen an (z.B. "3 Item(s) markiert", "X Einträge geladen")

---

### 7. Item-Bearbeitungsfunktionen

#### a) Merge Items (`_merge_items()`)

**Zweck:** Führt mehrere Items zusammen (addiert Anzahlen, übernimmt neuestes Datum)

**Ablauf:**
1. **Prüfung:** Mindestens 2 Items müssen markiert sein
2. **Dialog:** Zeigt Radiobutton-Dialog mit allen markierten Items
   - User wählt, welches Item behalten werden soll
3. **Berechnung:**
   - Neue Anzahl = Summe aller `Wieoft`-Werte
   - Neues Datum = Neuestes `LastUsed`-Datum
4. **Bestätigung:** Zeigt Zusammenfassung vor Ausführung
5. **Transaktion:**
   - Aktualisiert das behaltete Item
   - Löscht alle anderen markierten Items
   - Commit/Rollback bei Erfolg/Fehler

**SQL-Update:**
```sql
UPDATE {table} SET Wieoft = %s, LastUsed = %s WHERE id = %s
```

**SQL-Delete:**
```sql
DELETE FROM {table} WHERE id IN (%s,%s,...)
```

---

#### b) Item löschen (`_delete_items()`)

**Zweck:** Löscht markierte Items nach Bestätigung

**Ablauf:**
1. **Prüfung:** Mindestens 1 Item markiert
2. **Bestätigungsdialog:** Liste aller zu löschenden Items
3. **Transaktion:** Löscht alle markierten Items

**SQL:**
```sql
DELETE FROM {table} WHERE id IN (%s,%s,...)
```

---

#### c) Item umbenennen (`_rename_item()`)

**Zweck:** Ändert den Titel eines Items

**Ablauf:**
1. **Prüfung:** Genau 1 Item markiert
2. **Dialog:** `simpledialog.askstring()` mit aktuellem Titel als Initialwert
3. **Prüfung:** Neuer Titel darf nicht leer sein und muss sich vom alten unterscheiden
4. **Update:**

**SQL:**
```sql
UPDATE {table} SET Titel = %s WHERE id = %s
```

---

#### d) Position setzen (`_set_position()`)

**Zweck:** Setzt die Position (woimladen) für markierte Items

**Ablauf:**
1. **Prüfung:** Mindestens 1 Item markiert
2. **Dialog:** Combobox mit Werten aus positions.json (Format: "ID - Name")
3. **Validierung:** Position muss zwischen 1 und 21 liegen
4. **Transaktion:** Setzt Position für alle markierten Items

**SQL:**
```sql
UPDATE {table} SET woimladen = %s WHERE id = %s
```

**Sonderfall:** Doppelklick auf Position-Zelle in der Tabelle öffnet direkten Bearbeitungsdialog für dieses Item

---

#### e) Position bearbeiten (`_edit_position(item)`)

**Zweck:** Öffnet Dialog zum Bearbeiten der Position eines einzelnen Items (wird bei Doppelklick auf Position-Zelle aufgerufen)

**Ablauf:**
1. **Dialog:** Modaler Dialog mit Combobox für Positionen aus positions.json
2. **Initialwert:** Aktuelle Position des Items im Format "ID - Name" (leer wenn NULL)
3. **Validierung:** Position muss zwischen 1 und 21 liegen
4. **Speichern:** Aktualisiert die Position in der Datenbank
5. **Aktualisierung:** Lädt Daten neu und zeigt Erfolgsmeldung

**Parameter:**
- `item` (dict): Das zu bearbeitende Item mit allen Feldern

**Dialog-Inhalt:**
- Titel: "Position bearbeiten"
- Label: "Position für: {Titel}"
- Combobox: Werte aus positions.json (Format: "ID - Name"), manuelle Eingabe möglich
- Buttons: Speichern, Abbrechen
- Keybindings: Enter = Speichern, Escape = Abbrechen

**SQL:**
```sql
UPDATE {table} SET woimladen = %s WHERE id = %s
```

---

#### f) Schnellauswahl Position (`_show_quick_position_dialog(item)`)

**Zweck:** Schnelle Positionszuweisung per Klick - optimiert für Workflow

**Ablauf:**
1. **Öffnen:** Doppelklick auf beliebige Zelle in der Haupttabelle
2. **Anzeige:** Dialog mit allen 21 Positionen als Buttons in 2 Spalten (11 links, 10 rechts)
3. **Auswahl:** Einzelklick oder Doppelklick auf Position-Button
4. **Sofortige Zuweisung:** Position wird direkt zugewiesen, Dialog schließt automatisch

**Dialog-Inhalt:**
- Titel: "Position für: {Item-Titel}"
- Hinweis: "(Doppelklick zum Auswählen)"
- 21 Position-Buttons in 2 Spalten
- Aktuelle Position ist fett und blau markiert
- Schließen-Button und Escape zum Abbrechen

**Funktionen:**
- Einzelklick auf Button: Zuweisung
- Doppelklick auf Button: Zuweisung (alternativ)
- Escape: Dialog schließen
- Aktuelle Position wird visuell hervorgehoben

**Performance:**
- Nur lokales Update von `self.all_items`, kein kompletter DB-Reload
- Sofortige Tabellenaktualisierung nach Zuweisung

**SQL:**
```sql
UPDATE {table} SET woimladen = %s WHERE id = %s
```

---

#### g) Position zuweisen (`_show_position_assignment_dialog()`)

**Zweck:** Interaktive Positionsverwaltung mit JSON-basierten Positionsnamen

**Ablauf:**
1. **Hauptdialog:** Zeigt alle 21 Positionen aus `positions.json` als Radiobuttons
2. **Auswahl:** User wählt eine Position (Format: "ID - Name")
3. **Detailfenster:** Klick auf "Kategorie zuweisen" öffnet Detailfenster für diese Position
4. **Ansicht:** Standardmäßig werden alle Items MIT dieser Position angezeigt
5. **Aktionen pro Item:**
   - Rotes Kreuz (✗): Entfernt Position (setzt auf NULL)
   - Grüner + (➕): Weist Position zu

**Detailfenster-Funktionen:**
- **Filtermodi:**
  - "Null-Einträge anzeigen": Zeigt nur Items mit NULL Position
  - "Alle Einträge anzeigen": Zeigt alle Items
- **Live-Filter:** Textfeld filtert bei jedem Tastendruck
- **Dynamische Buttons:** ✗ für Items mit dieser Position, ➕ für andere

**Dateien:**
- `positions.json`: Enthält 21 Positions-Einträge mit `id` und `name`

**SQL-Operationen:**
```sql
-- Zuweisen: UPDATE {table} SET woimladen = %s WHERE id = %s
-- Entfernen: UPDATE {table} SET woimladen = NULL WHERE id = %s
```

---

#### f) Zellen-Doppelklick (`_on_cell_double_click(event)`)

**Zweck:** Reagiert auf Doppelklick auf Treeview-Zellen

**Ablauf:**
1. **Identifikation:** Ermittle Zeile (Item-ID) und Spalte
2. **Prüfung:** Nur die 6. Spalte (`#6`) ist bearbeitbar - dies ist die **Status**-Spalte
3. **Aktion:** Öffnet `_edit_position()`-Dialog für das entsprechende Item

**Spalten-IDs:**
- `#1`: ID
- `#2`: Titel  
- `#3`: Anzahl
- `#4`: Letzter Einkauf
- `#5`: Menge
- `#6`: Status (im Code als bearbeitbar konfiguriert, öffnet aber Position-Dialog)
- `#7`: Position

**Hinweis:** Aktuell prüft der Code auf Spalte `#6` (Status), öffnet aber den Position-Bearbeitungsdialog. Dies könnte ein Bug sein - die Prüfung sollte wahrscheinlich auf `#7` (Position) erfolgen, um mit dem Dialog übereinzustimmen.

---

#### g) Aktiv-Status setzen (`_set_aktiv()`)

**Zweck:** Setzt den Aktiv-Status für markierte Items

**Ablauf:**
1. **Prüfung:** Mindestens 1 Item markiert
2. **Dialog:** Combobox mit Werten 1, 2, 3
3. **Validierung:** Status muss zwischen 1 und 3 liegen
4. **Transaktion:** Setzt Status für alle markierten Items

**SQL:**
```sql
UPDATE {table} SET Aktiv = %s WHERE id = %s
```

**Anzeige:** In der Tabelle wird `Aktiv` als "Aktiv" oder "Inaktiv" angezeigt (basierend auf dem Wert: nicht 0 = Aktiv, 0 = Inaktiv)

---

### 8. Titel-Normalisierung (`_normalize_title(text)`)

**Zweck:** Normalisiert einen Titel für die Duplikaterkennung durch Entfernen von Sonderzeichen und Leerzeichen

**Ablauf:**
1. Entfernt alle Nicht-Alphanumerischen Zeichen (außer Leerzeichen) mit Regex: `[^a-zA-Z0-9äöüßÄÖÜ\s]`
2. Entfernt alle Leerzeichen
3. Konvertiert zu Kleinbuchstaben

**Rückgabe:** Normalisierter String

**Beispiele:**
- `"Milch 1,5%"` → `"milch15"` (Komma und % entfernt, Leerzeichen entfernt)
- `"Kaffee (gemahlen)"` → `"kaffeegemahlen"` (Klammer entfernt, Leerzeichen entfernt)
- `"Joghurt, Natur"` → `"joghurtnatur"` (Komma und Leerzeichen entfernt)
- `"Milch"` → `"milch"`
- `"Äpfel & Birnen"` → `"äpfelbirnen"` (Sonderzeichen entfernt)

**Verwendung:** Wird im Doppelfilter verwendet, um Duplikate mit leicht unterschiedlichen Schreibweisen zu erkennen. Items mit identischen normalisierten Titeln werden als Duplikate erkannt.

---

### 9. Doppelfilter (`_show_duplicates()`)

**Zweck:** Zeigt nur Items an, deren normalisierte Titel mehrmals in der Datenbank vorkommt

**Ablauf:**
1. Normalisiert jeden Titel mit `_normalize_title()`
2. Zählt Vorkommen jedes normalisierten Titels
3. Filtert Items, deren normalisierter Titel mehr als einmal vorkommt
4. Sortiert und zeigt nur diese Items an
5. Setzt Suchfeld zurück

**Beispiel:**
- Items: ["Milch", "Milch", "Eier", "Brot", "Brot (Vollkorn)"]
- Normalisiert: ["milch", "milch", "eier", "brot", "brotvollkorn"]
- Gefiltert: ["Milch", "Milch"] (beide haben normalisierten Titel "milch")

**Weitere Beispiele:**
- Items: ["Kaffee (gemahlen)", "Kaffee gemahlen", "Tee"]
- Normalisiert: ["kaffeegemahlen", "kaffeegemahlen", "tee"]
- Gefiltert: ["Kaffee (gemahlen)", "Kaffee gemahlen"] (beide haben normalisierten Titel "kaffeegemahlen")

**Hinweis:** Der Filter findet nur Items, deren normalisierte Titel exakt identisch sind. Unterschiedliche Schreibweisen wie "Milch" und "Milch 1,5%" werden nicht als Duplikate erkannt, da ihre Normalisierungen "milch" bzw. "milch15" unterschiedlich sind.

---

### 10. Suchfunktionen

#### Live-Suche (`_on_search(event)`)
- Wird bei jedem Tastenanschlag im Suchfeld ausgelöst
- Filtert Items in Echtzeit

#### Manuelle Suche (`_apply_search()`)
- Wird durch Klick auf "Suche"-Button ausgelöst

#### Suche zurücksetzen (`_reset_search()`)
- Löscht Suchfeld-Inhalt
- Zeigt alle Items an

---

### 11. Sortierungsfunktionen

#### Spalte sortieren (`_sort_column(col)`)
- Wird bei Klick auf Spaltenüberschrift ausgelöst
- **Logik:**
  - Gleiche Spalte: Richtung umkehren (ASC ↔ DESC)
  - Neue Spalte: Standardmäßig ASC
- Ruft `_filter_and_sort_data()` auf
- Aktualisiert Sortierpfeile

#### Sortierpfeile aktualisieren (`_update_sort_arrows()`)
- Fügt Pfeile (↑/↓) zu den Spaltenüberschriften hinzu
- Zeigt aktuelle Sortierspalte und -richtung an

---

### 12. Tabellen-Update (`_update_table()`)

**Zweck:** Aktualisiert die Treeview-Tabelle mit den gefilterten Items

**Ablauf:**
1. Löscht alle aktuellen Einträge
2. Fügt neue Einträge aus `self.filtered_items` ein
3. Behält Auswahl markierter Items bei
4. Formatierung:
   - Position: Leere Zelle wenn `NULL`
   - Status: "Aktiv" wenn `Aktiv != 0`, sonst "Inaktiv"
   - Markierte Items: Hervorhebung mit grauem Hintergrund

---

### 13. Auswahl-Handling

#### Auswahl ändern (`_on_select(event)`)
- Wird bei Änderungen der Treeview-Auswahl ausgelöst
- Aktualisiert `self.selected_ids`
- Aktiviert/Deaktiviert Buttons basierend auf Auswahl:
  - Merge: ≥2 Items
  - Löschen: ≥1 Item
  - Umbenennen: =1 Item
  - Position/Aktiv setzen: ≥1 Item

#### Markierte Items abrufen (`_get_selected_items()`)
- Gibt Liste aller markierten Items zurück
- Filtert `self.all_items` nach `self.selected_ids`

---

## Fehlerbehebung

### Häufige Probleme

#### 1. "Access denied for user 'uwe'@'192.168.10.135@TinyStar.fritzbox'"

**Ursache:** MySQL erhält den Hostnamen statt der IP und findet keinen passenden Benutzer.

**Lösungen:**
1. **DNS-Lookup deaktivieren** (empfohlen):
   ```ini
   # In /etc/mysql/my.cnf oder mysqld.cnf
   [mysqld]
   skip-name-resolve
   ```
   → MySQL nutzt dann nur IPs

2. **Benutzer für IP erstellen:**
   ```sql
   CREATE USER 'uwe'@'192.168.10.%' IDENTIFIED BY 'passwort';
   GRANT ALL PRIVILEGES ON database.* TO 'uwe'@'192.168.10.%';
   FLUSH PRIVILEGES;
   ```

3. **Benutzer für Hostnamen erstellen:**
   ```sql
   CREATE USER 'uwe'@'TinyStar.fritzbox' IDENTIFIED BY 'passwort';
   GRANT ALL PRIVILEGES ON database.* TO 'uwe'@'TinyStar.fritzbox';
   FLUSH PRIVILEGES;
   ```

4. **Benutzer für alle Hosts:** (unsicher!)
   ```sql
   CREATE USER 'uwe'@'%' IDENTIFIED BY 'passwort';
   GRANT ALL PRIVILEGES ON database.* TO 'uwe'@'%';
   FLUSH PRIVILEGES;
   ```

#### 2. MySQL-Bind-Adresse

Falls MySQL nur lokal erreichbar ist:
```ini
# In /etc/mysql/my.cnf
[mysqld]
bind-address = 0.0.0.0  # Alle Interfaces
# bind-address = 127.0.0.1  # Nur localhost (Standard)
```

#### 3. Firewall

```bash
# Port 3306 öffnen (MySQL-Standardport)
sudo ufw allow 3306/tcp
sudo ufw reload
```

#### 4. Datei `.ht_cred.php` nicht gefunden

**Fehler:** `FileNotFoundError` oder `AttributeError` bei Regex

**Lösung:**
- Pfad in `_read_php_credentials()` anpassen (Zeile 44)
- Datei muss lesbar sein: `chmod 600 .ht_cred.php`
- PHP-Format prüfen (Variablen müssen in einfache Hochkommas): `$dbserver = 'localhost';`

#### 5. MySQL-Connection-Error

**Mögliche Ursachen:**
- Falsche Credentials in `.ht_cred.php`
- MySQL-Server nicht erreichbar
- Port 3306 blockiert
- Benutzer hat keine Rechte auf die Datenbank/Tabelle

**Debugging:**
```bash
# Manuelle Verbindung testen
mysql -h DB_HOST -u BENUTZER -p -D DATENBANK
```

---

## Sicherheitshinweise

### 1. Credentials
- **Niemals** `.ht_cred.php` in Version Control committen
- Dateiberechtigungen: `chmod 600 .ht_cred.php`
- Für Produktion: Umgebungsvariablen oder sichere Konfiguration nutzen

### 2. MySQL-Benutzer
- **Nicht** `%`-Hosts in Produktion verwenden
- Immer spezifische IPs oder Subnetze whitelisten
- Minimale Rechte vergeben (nicht `ALL PRIVILEGES` sondern nur `SELECT, INSERT, UPDATE, DELETE`)

**Beispiel für sichere Rechte:**
```sql
CREATE USER 'app_user'@'192.168.10.%' IDENTIFIED BY 'sicheres_passwort';
GRANT SELECT, INSERT, UPDATE, DELETE ON database.table TO 'app_user'@'192.168.10.%';
FLUSH PRIVILEGES;
```

### 3. SQL-Injection
- **Aktueller Code:** verwendet parameterisierte Queries (sicher)
- **Beispiel:**
  ```python
  # SICHER: Parameterisiert
  self.cursor.execute("UPDATE ... SET Titel = %s WHERE id = %s", (new_title, item_id))
  
  # UNSICHER: String-Formatierung
  # self.cursor.execute(f"UPDATE ... SET Titel = '{new_title}' WHERE id = {item_id}")
  ```
- **Ausnahme:** Spaltennamen in `ORDER BY` sind nicht parameterisierbar
  - Aber: Spaltennamen kommen aus internem Mapping, nicht von Benutzereingabe

### 4. Netzwerk
- **skip-name-resolve** aktivieren (verhindert DNS-Lookup-Angriffe)
- MySQL auf interne Netzwerke beschränken
- Firewall-Regeln restriktiv gestalten

---

## Code-Struktur Analyse

### Wichtige Design-Entscheidungen

1. **Single-Responsibility:**
   - Jede Methode hat eine klare Aufgabe
   - GUI, DB-Zugriff und Business-Logik sind getrennt

2. **Transaktionen:**
   - Alle Schreiboperationen nutzen Transaktionen
   - Automatisches Rollback bei Fehlern

3. **Live-Suche:**
   - Suchfeld hat `<KeyRelease>`-Binding für Echtzeit-Filterung
   - Effizient durch Client-seitige Filterung

4. **Multi-Select:**
   - `selectmode='extended'` ermöglicht Markieren mehrerer Items
   - Button-States werden dynamisch angepasst

5. **Dialoge:**
   - Modale Dialoge (`grab_set()`, `transient()`) blockieren Hauptfenster
   - Standard-Keybindings: Enter = OK, Escape = Abbrechen

### Performance-Optimierungen

1. **Client-seitige Filterung:**
   - Alle Daten werden einmal geladen (`self.all_items`)
   - Filterung/Sortierung erfolgt lokal (keine wiederholten DB-Queries)

2. **Lazy-Loading:**
   - Nur bei "Aktualisieren" wird neu von der DB geladen

3. **Effiziente Updates:**
   - Batch-Operations (z.B. `IN`-Klausel für Löschungen)
   - Minimale GUI-Updates

### Möglige Verbesserungen

1. **Pagination:**
   - Bei großen Datenbanken: Server-seitige Pagination

2. **Asynchrones Laden:**
   - DB-Queries in Background-Thread ausführen

3. **Caching:**
   - Credentials/Verbindung caching

4. **Konfiguration:**
   - Externe Konfigurationsdatei (JSON/YAML) statt PHP

5. **Logging:**
   - Fehler- und Aktionslogging

---

## Entwickler-Hinweise

### Code-Stil
- **Python:** PEP 8 (meistens)
- **Namen:** `snake_case` für Methoden, `CamelCase` für Klassen
- **Dokumentation:** Docstrings für alle öffentlichen Methoden
- **Fehlerbehandlung:** Try-Except-Blöcke mit Benutzerfeedback

### Abhängigkeiten
```
main.py
├── tkinter (Standardbibliothek)
│   ├── ttk (Themed Widgets)
│   ├── messagebox
│   └── simpledialog
├── mysql.connector (extern)
└── re (Standardbibliothek)
```

### Erweiterbarkeit

**Neue Funktionen hinzufügen:**
1. Neue Methode in `DBAdmin`-Klasse erstellen
2. Button in `_create_widgets()` hinzufügen
3. Callback-Verknüpfung herstellen

**Beispiel: Neue Spalte "Kategorie"**
```python
# In _create_widgets()
columns = ('id', 'Titel', 'Kategorie', 'Anzahl', ...)

# In load_data()
query = "SELECT ..., Kategorie FROM ..."

# In _update_table()
values=(..., item['Kategorie'], ...)
```

---

## Glückwunsch! 🎉

Sie haben nun ein vollständiges Verständnis des **Nigsvergessen DB Admin**-Tools. 
Diese Dokumentation deckt alle Funktionen, die Architektur und häufige Probleme ab.

Bei weiteren Fragen oder Erweiterungswünschen wenden Sie sich bitte an den Entwickler.
