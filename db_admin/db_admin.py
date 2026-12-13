#!/usr/bin/env python3
"""
Datenbank-Administrations-Tool für Nigsvergessen Einkaufsliste
Liest Credentials aus .ht_cred.php und bietet Tkinter-GUI für:
- Anzeige aller Einträge (Titel, Anzahl, letztes Datum, Position)
- Subtext-Suche
- Markieren mehrerer Items
- Merge: mehrere Items zusammenführen (Anzahl addieren, letztes Datum übernehmen)
- Umbenennen
- Löschen
"""

import re
import sys
import json
import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import mysql.connector
from datetime import datetime


def get_resource_path(relative_path):
    """Liefert den korrekten Pfad zu Ressourcen-Dateien (für PyInstaller --onefile)"""
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller --onefile: Dateien sind im temporären Verzeichnis
        base_path = sys._MEIPASS
    else:
        # Normale Ausführung: Dateien sind im Skript-Verzeichnis
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


# Combobox-Eintrag zum Löschen der Position (woimladen = NULL)
NO_POSITION_ENTRY = "0 - Keine Position"


class DBAdmin:
    def __init__(self, root):
        self.root = root
        self.root.title("Nigsvergessen DB Admin")
        self.root.geometry("1000x600")
        
        # Credentials aus PHP-Datei lesen
        self.credentials = self._read_php_credentials()
        
        # Variablen
        self.conn = None
        self.cursor = None
        self.selected_ids = set()
        self.all_items = []
        self.filtered_items = []
        self.sort_column = 'Titel'
        self.sort_order = 'ASC'
        self.positions = []  # Positionsdaten aus JSON
        
        # Positionen laden
        self._load_positions()
        
        # GUI aufbauen
        self._create_widgets()
        
        # Datenbankverbindung und Daten laden
        self._connect_db()
        self.load_data()
    
    def _read_php_credentials(self):
        """Liest Datenbank-Credentials aus .ht_cred.php"""
        php_file = get_resource_path(".ht_cred.php")
        creds = {}
        with open(php_file, 'r') as f:
            content = f.read()
            # Extrahiere Variablen mit Regex
            creds['host'] = re.search(r"\$dbserver\s*=\s*'([^']+)'", content).group(1)
            creds['database'] = re.search(r"\$database\s*=\s*'([^']+)'", content).group(1)
            creds['table'] = re.search(r"\$table\s*=\s*'([^']+)'", content).group(1)
            creds['user'] = re.search(r"\$user\s*=\s*'([^']+)'", content).group(1)
            creds['password'] = re.search(r"\$pw\s*=\s*'([^']+)'", content).group(1)
        return creds
    
    def _load_positions(self):
        """Lädt Positionsdaten aus positions.json. Falls Datei nicht existiert, werden Standard-Positionen 1-21 erstellt."""
        json_file = get_resource_path("positions.json")
        
        if os.path.exists(json_file):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.positions = data.get('positions', [])
            except (json.JSONDecodeError, Exception) as e:
                # Falls JSON ungültig, Standard-Positionen erstellen
                self.positions = [{"id": i, "name": f"Position {i}"} for i in range(1, 22)]
        else:
            # Standard-Positionen erstellen
            self.positions = [{"id": i, "name": f"Position {i}"} for i in range(1, 22)]
        
        # Sicherstellen, dass alle IDs 1-21 vorhanden sind
        existing_ids = {p['id'] for p in self.positions}
        for i in range(1, 22):
            if i not in existing_ids:
                self.positions.append({"id": i, "name": f"Position {i}"})
        
        # Nach ID sortieren
        self.positions.sort(key=lambda x: x['id'])
    
    def _connect_db(self):
        """Stellt Verbindung zur MySQL-Datenbank her"""
        try:
            self.conn = mysql.connector.connect(
                host=self.credentials['host'],
                user=self.credentials['user'],
                password=self.credentials['password'],
                database=self.credentials['database']
            )
            self.cursor = self.conn.cursor(dictionary=True)
        except mysql.connector.Error as e:
            messagebox.showerror("Datenbankfehler", f"Verbindung fehlgeschlagen: {e}")
            self.root.destroy()
            sys.exit(1)
    
    def _normalize_title(self, text):
        """Normalisiert einen Titel: entfernt Sonderzeichen und Leerzeichen"""
        # Entferne alle Nicht-Alphanumerischen Zeichen (außer Leerzeichen)
        normalized = re.sub(r'[^a-zA-Z0-9äöüßÄÖÜ\s]', '', text)
        # Entferne Leerzeichen
        normalized = normalized.replace(' ', '')
        # Konvertiere zu Kleinbuchstaben
        return normalized.lower()

    def _position_value(self, value):
        """Gibt Positionswerte unabhängig vom Datenbank-Typ vergleichbar zurück."""
        if value is None or value == '':
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return value
    
    def _get_position_display(self, position_id):
        """Gibt die Anzeige für eine Position zurück: 'ID - Name' oder leer"""
        if position_id is None or position_id == '':
            return ''
        try:
            pos_id = int(position_id)
            for pos in self.positions:
                if pos['id'] == pos_id:
                    return f"{pos_id} - {pos['name']}"
            return str(position_id)
        except (TypeError, ValueError):
            return str(position_id) if position_id else ''
    
    def _bind_mousewheel(self, canvas, scrollbar_orient=tk.VERTICAL):
        """Bindet Mausrad-Events an ein Canvas für Scrolling"""
        def _on_mousewheel(event):
            if scrollbar_orient == tk.VERTICAL:
                canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            else:
                canvas.xview_scroll(int(-1*(event.delta/120)), "units")
        
        def _bind_to_mousewheel(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        def _unbind_from_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        
        canvas.bind('<Enter>', _bind_to_mousewheel)
        canvas.bind('<Leave>', _unbind_from_mousewheel)
    
    def load_data(self, filter_text=""):
        """Lädt Daten aus der Datenbank"""
        try:
            query = f"SELECT id, Titel, Menge, Aktiv, LastUsed, Wieoft, woimladen FROM {self.credentials['table']} ORDER BY Titel ASC"
            self.cursor.execute(query)
            self.all_items = self.cursor.fetchall()
            self._filter_and_sort_data(filter_text)
        except mysql.connector.Error as e:
            messagebox.showerror("Datenbankfehler", f"Fehler beim Laden: {e}")
    
    def _filter_and_sort_data(self, filter_text=""):
        """Filtert und sortiert Items"""
        # Filter
        if not filter_text:
            filtered = self.all_items
        else:
            filtered = [
                item for item in self.all_items
                if filter_text.lower() in item['Titel'].lower()
            ]
        
        # Sort
        self.filtered_items = self._sort_items(filtered)
        self._update_table()
    
    def _sort_items(self, items):
        """Sortiert Items nach aktueller Spalte und Richtung"""
        if not items:
            return items
        
        # Map Spaltennamen zu Datenbankfeldern
        col_map = {
            'id': 'id',
            'Titel': 'Titel',
            'Anzahl': 'Wieoft',
            'Letzter Einkauf': 'LastUsed',
            'Menge': 'Menge',
            'Status': 'Aktiv',
            'Position': 'woimladen'
        }
        
        col = col_map.get(self.sort_column, 'Titel')
        reverse = (self.sort_order == 'DESC')
        
        # Spezialbehandlung für Status (Aktiv/Inaktiv)
        if col == 'Aktiv':
            return sorted(items, key=lambda x: x[col], reverse=reverse)
        
        # Für Datum Felder
        if col == 'LastUsed':
            return sorted(items, key=lambda x: x[col] if x[col] else '0000-00-00', reverse=reverse)
        
        # Für Position (woimladen) - NULL Werte als 0 behandeln
        if col == 'woimladen':
            return sorted(items, key=lambda x: x[col] if x[col] is not None else 0, reverse=reverse)
        
        # Standard Sortierung
        return sorted(items, key=lambda x: x[col] if x[col] is not None else '', reverse=reverse)
    
    def _sort_column(self, col):
        """Wird aufgerufen, wenn auf eine Spaltenüberschrift geklickt wird"""
        # Map Spaltennamen
        col_map = {
            'id': 'id',
            'Titel': 'Titel',
            'Anzahl': 'Anzahl',
            'Letzter Einkauf': 'Letzter Einkauf',
            'Menge': 'Menge',
            'Status': 'Status',
            'Position': 'Position'
        }
        
        actual_col = col_map.get(col, 'Titel')
        
        # Wenn gleiche Spalte, Richtung umkehren
        if actual_col == self.sort_column:
            self.sort_order = 'DESC' if self.sort_order == 'ASC' else 'ASC'
        else:
            # Neue Spalte, standardmäßig aufsteigend
            self.sort_column = actual_col
            self.sort_order = 'ASC'
        
        # Neu sortieren und Tabelle aktualisieren
        self._filter_and_sort_data(self.search_entry.get())
        
        # Pfeile in den Spaltenüberschriften aktualisieren
        self._update_sort_arrows()
    
    def _update_sort_arrows(self):
        """Aktualisiert die Pfeile in den Spaltenüberschriften"""
        for col in self.tree["columns"]:
            arrow = " ↓" if col == self.sort_column and self.sort_order == 'DESC' else " ↑" if col == self.sort_column and self.sort_order == 'ASC' else ""
            self.tree.heading(col, text=col + arrow)
    
    def _update_table(self):
        """Aktualisiert die Tabellenansicht"""
        # Alte Einträge entfernen
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        # Neue Einträge einfügen
        for item in self.filtered_items:
            is_selected = item['id'] in self.selected_ids
            tags = ('selected',) if is_selected else ()
            
            # Position (woimladen): mit Name aus JSON
            position = self._get_position_display(item.get('woimladen'))
            
            self.tree.insert(
                '', 'end',
                iid=item['id'],
                values=(
                    item['id'],
                    item['Titel'],
                    item['Wieoft'],
                    item['LastUsed'],
                    item['Menge'],
                    "Aktiv" if item['Aktiv'] else "Inaktiv",
                    position
                ),
                tags=tags
            )
        
        # Auswahl beibehalten
        for item_id in self.selected_ids:
            if item_id in [item['id'] for item in self.filtered_items]:
                self.tree.selection_add(item_id)
    
    def _create_widgets(self):
        """Erstellt alle GUI-Elemente"""
        # Hauptframe
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Suchframe
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(search_frame, text="Suche (Subtext):").pack(side=tk.LEFT, padx=5)
        self.search_entry = ttk.Entry(search_frame, width=50)
        self.search_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        self.search_entry.bind('<KeyRelease>', self._on_search)
        
        ttk.Button(search_frame, text="Suche", command=self._apply_search).pack(side=tk.LEFT, padx=5)
        ttk.Button(search_frame, text="Zurücksetzen", command=self._reset_search).pack(side=tk.LEFT, padx=5)
        
        # Tabellenframe
        table_frame = ttk.Frame(main_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Treeview (Tabelle) mit Scrollbar
        columns = ('id', 'Titel', 'Anzahl', 'Letzter Einkauf', 'Menge', 'Status', 'Position')
        
        # Container für Treeview + Scrollbar
        tree_container = ttk.Frame(table_frame)
        tree_container.pack(fill=tk.BOTH, expand=True)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_container, orient=tk.VERTICAL)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Treeview
        self.tree = ttk.Treeview(
            tree_container, 
            columns=columns, 
            show='headings', 
            selectmode='extended',
            yscrollcommand=scrollbar.set
        )
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.tree.yview)
        
        # Mausrad-Scrolling für Treeview
        self.tree.bind('<MouseWheel>', lambda e: self.tree.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self._sort_column(c))
            # Spaltenbreiten optimieren: Position breiter, andere schmäler
            if col == 'Position':
                width = 180  # Breiter für "ID - Positionsname" (z.B. "1 - Obst & Gemüse")
            elif col == 'Titel':
                width = 280  # Etwas schmäler als vorher
            elif col == 'Letzter Einkauf':
                width = 120  # Mehr Platz für Datum
            elif col == 'Menge':
                width = 80   # Schmäler
            elif col == 'Status':
                width = 70   # Schmäler
            elif col == 'Anzahl':
                width = 70   # Schmäler
            else:  # ID
                width = 50   # Schmäler
            self.tree.column(col, width=width, anchor=tk.W)
        
        self.tree.bind('<<TreeviewSelect>>', self._on_select)
        self.tree.bind('<Double-1>', self._on_cell_double_click)
        
        # Sortierung initialisieren (Pfeil für Standard-Spalte setzen)
        self._update_sort_arrows()
        
        # Button-Frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="Merge markierte Items", 
                   command=self._merge_items, state=tk.DISABLED).pack(side=tk.LEFT, padx=(0, 5))
        self.merge_btn = button_frame.winfo_children()[-1]
        
        ttk.Button(button_frame, text="Markierte löschen", 
                   command=self._delete_items, state=tk.DISABLED).pack(side=tk.LEFT, padx=0)
        self.delete_btn = button_frame.winfo_children()[-1]
        
        ttk.Button(button_frame, text="Item umbenennen", 
                   command=self._rename_item, state=tk.DISABLED).pack(side=tk.LEFT, padx=0)
        self.rename_btn = button_frame.winfo_children()[-1]
        
        ttk.Button(button_frame, text="Doppelfilter", 
                   command=self._show_duplicates).pack(side=tk.LEFT, padx=0)
        
        ttk.Button(button_frame, text="Setze Position", 
                   command=self._set_position, state=tk.DISABLED).pack(side=tk.LEFT, padx=0)
        self.set_pos_btn = button_frame.winfo_children()[-1]
        
        ttk.Button(button_frame, text="Aktiv ändern", 
                   command=self._set_aktiv, state=tk.DISABLED).pack(side=tk.LEFT, padx=0)
        self.set_aktiv_btn = button_frame.winfo_children()[-1]
        
        ttk.Button(button_frame, text="Multipositionsbearbeitung", 
                   command=self._show_position_assignment_dialog).pack(side=tk.LEFT, padx=0)
        
        # Aktualisieren-Button ganz rechts
        ttk.Button(button_frame, text="Aktualisieren", 
                   command=self._refresh_data).pack(side=tk.RIGHT, padx=5)
        
        # Statuszeile
        self.status_label = ttk.Label(main_frame, text="Bereit")
        self.status_label.pack(fill=tk.X, pady=5)
        
        # Treeview-Stile
        self.tree.tag_configure('selected', background='#e0e0ff')
        
        # Style für aktuelle Position im Schnellauswahl-Dialog
        self.style = ttk.Style()
        self.style.configure('Current.TButton', font=('Helvetica', 10, 'bold'), foreground='blue')
    
    def _on_search(self, event=None):
        """Wird bei jeder Tasteneingabe im Suchfeld aufgerufen"""
        self._filter_and_sort_data(self.search_entry.get())
    
    def _apply_search(self):
        """Wendet die Suche an"""
        self._filter_and_sort_data(self.search_entry.get())
    
    def _reset_search(self):
        """Setzt die Suche zurück"""
        self.search_entry.delete(0, tk.END)
        self._filter_and_sort_data("")
    
    def _refresh_data(self):
        """Lädt die Daten neu"""
        self.load_data(self.search_entry.get())
        self.status_label.config(text=f"{len(self.all_items)} Einträge geladen")
        # Sortierung wiederherstellen
        self._update_sort_arrows()
    
    def _on_select(self, event=None):
        """Wird bei Auswahländerung aufgerufen"""
        selected = self.tree.selection()
        self.selected_ids = set()
        for item_id in selected:
            self.selected_ids.add(int(item_id))
        
        # Buttons aktivieren/deaktivieren
        count = len(self.selected_ids)
        self.merge_btn.config(state=tk.NORMAL if count > 1 else tk.DISABLED)
        self.delete_btn.config(state=tk.NORMAL if count > 0 else tk.DISABLED)
        self.rename_btn.config(state=tk.NORMAL if count == 1 else tk.DISABLED)
        self.set_pos_btn.config(state=tk.NORMAL if count > 0 else tk.DISABLED)
        self.set_aktiv_btn.config(state=tk.NORMAL if count > 0 else tk.DISABLED)
        
        self.status_label.config(text=f"{count} Item(s) markiert")
    
    def _get_selected_items(self):
        """Gibt die markierten Items zurück"""
        items = []
        for item in self.all_items:
            if item['id'] in self.selected_ids:
                items.append(item)
        return items
    
    def _on_cell_double_click(self, event):
        """Wird aufgerufen, wenn auf eine Zelle doppelgeklickt wird"""
        # Ermittle, auf welche Zeile geklickt wurde
        item = self.tree.identify_row(event.y)
        
        if not item:
            return
        
        # Item-ID und Daten holen
        item_id = int(item)
        item_data = None
        for it in self.all_items:
            if it['id'] == item_id:
                item_data = it
                break
        
        if not item_data:
            return
        
        # Schnellauswahl-Dialog für Position öffnen
        self._show_quick_position_dialog(item_data)
    
    def _edit_position(self, item):
        """Öffnet Dialog zum Bearbeiten der Position (woimladen)"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Position bearbeiten")
        dialog.transient(self.root)
        dialog.update_idletasks()  # Fenster erst initialisieren
        dialog.grab_set()
        
        current_pos = item.get('woimladen', '') or ''
        
        ttk.Label(dialog, text=f"Position für: {item['Titel']}").pack(pady=10, padx=10)
        
        # Dropdown (Combobox) für Position 1-21 mit Namen
        pos_var = tk.StringVar()
        pos_values = [NO_POSITION_ENTRY] + [f"{pos['id']} - {pos['name']}" for pos in self.positions]
        
        # Aktuelle Position finden und im Format "ID - Name" setzen
        if current_pos:
            try:
                current_pos_int = int(current_pos)
                # Finde den Positionsnamen
                for pos in self.positions:
                    if pos['id'] == current_pos_int:
                        pos_var.set(f"{pos['id']} - {pos['name']}")
                        break
            except (ValueError, TypeError):
                pass
        if not pos_var.get():
            # Keine Position gesetzt -> "Keine Position" vorselektieren
            pos_var.set(NO_POSITION_ENTRY)
        
        combo = ttk.Combobox(
            dialog,
            textvariable=pos_var,
            values=pos_values,
            state='normal',
            width=20,
            height=22  # Alle 22 Einträge anzeigen (inkl. "Keine Position")
        )
        combo.pack(pady=5, padx=10)
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10, padx=10, fill=tk.X)
        
        def save():
            new_pos = pos_var.get()
            if new_pos:
                try:
                    # Extrahiere die ID aus dem Format "X - Name"
                    new_pos_int = int(new_pos.split('-')[0].strip())
                    if new_pos_int == 0:
                        # "Keine Position" gewählt: Position löschen (NULL setzen)
                        new_value = None
                        status_text = f"Position für '{item['Titel']}' gelöscht"
                    else:
                        # Plausicheck: 1-21
                        if new_pos_int < 1 or new_pos_int > 21:
                            messagebox.showwarning("Fehler", "Position muss zwischen 1 und 21 liegen!")
                            return
                        new_value = new_pos_int
                        status_text = f"Position für '{item['Titel']}' auf {new_pos_int} geändert"
                    update_sql = f"UPDATE {self.credentials['table']} SET woimladen = %s WHERE id = %s"
                    self.cursor.execute(update_sql, (new_value, item['id']))
                    self.conn.commit()
                    dialog.destroy()
                    self._refresh_data()
                    self.status_label.config(text=status_text)
                except ValueError:
                    messagebox.showwarning("Fehler", "Bitte eine gültige Position auswählen!")
                except Exception as e:
                    self.conn.rollback()
                    messagebox.showerror("Fehler", f"Speichern fehlgeschlagen: {e}")
            else:
                dialog.destroy()
        
        ttk.Button(btn_frame, text="Speichern", command=save).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Abbrechen", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        dialog.bind('<Return>', lambda e: save())
        dialog.bind('<Escape>', lambda e: dialog.destroy())
        
        dialog.wait_window()
    
    def _show_quick_position_dialog(self, item):
        """Schnellauswahl-Dialog: Zeigt alle Positionen als doppelklickbare Buttons in 2 Spalten"""
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Position für: {item['Titel']}")
        dialog.transient(self.root)
        dialog.update_idletasks()
        dialog.grab_set()
        
        # Fenstergröße anpassen (21 Positionen + Buttons brauchen mehr Platz)
        dialog.geometry("500x550")
        
        # Hauptframe
        main_frame = ttk.Frame(dialog, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text=f"Wählen Sie eine Position für '{item['Titel']}':", font=('Helvetica', 10, 'bold')).pack(pady=5)
        ttk.Label(main_frame, text="(Doppelklick zum Auswählen)", font=('Helvetica', 9), foreground='gray').pack(pady=(0, 10))
        
        # Frame für Positionen in 2 Spalten
        pos_frame = ttk.Frame(main_frame)
        pos_frame.pack(fill=tk.BOTH, expand=True)
        
        # 2 Spalten für Positionen (11 links, 10 rechts)
        left_col = ttk.Frame(pos_frame)
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        right_col = ttk.Frame(pos_frame)
        right_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        # Buttons für jede Position erstellen
        for i, pos in enumerate(self.positions):
            pos_text = f"{pos['id']} - {pos['name']}"
            
            # Rahmen für jeden Button mit Hintergrund-Farbe
            btn_frame = ttk.Frame(left_col if i < 11 else right_col)
            btn_frame.pack(fill=tk.X, pady=2)
            
            # Button mit Doppelklick-Event
            btn = ttk.Button(
                btn_frame,
                text=pos_text,
                command=lambda p=pos['id'], d=dialog: self._quick_assign_position(item['id'], p, item['Titel'], d)
            )
            btn.pack(fill=tk.X, padx=5)
            
            # Doppelklick-Binding
            btn.bind('<Double-1>', lambda e, p=pos['id'], d=dialog: self._quick_assign_position(item['id'], p, item['Titel'], d))
            
            # Aktuelle Position markieren
            current_pos = item.get('woimladen', '') or ''
            try:
                if current_pos and int(current_pos) == pos['id']:
                    btn.config(style='Current.TButton')
            except (ValueError, TypeError):
                pass
        
        # Schließen-Button
        ttk.Button(main_frame, text="Abbrechen", command=dialog.destroy).pack(pady=10)
        
        dialog.bind('<Escape>', lambda e: dialog.destroy())
        dialog.wait_window()
    
    def _quick_assign_position(self, item_id, position_id, item_title, dialog):
        """Weist schnell eine Position zu und schließt den Dialog"""
        try:
            update_sql = f"UPDATE {self.credentials['table']} SET woimladen = %s WHERE id = %s"
            self.cursor.execute(update_sql, (position_id, item_id))
            self.conn.commit()
            
            # Local update für Performance
            for item in self.all_items:
                if item['id'] == item_id:
                    item['woimladen'] = position_id
                    break
            
            # Tabelle aktualisieren
            self._update_table()
            
            # Dialog schließen
            dialog.destroy()
            
            self.status_label.config(text=f"Position {position_id} für '{item_title}' gesetzt")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Fehler", f"Zuweisung fehlgeschlagen: {e}")
    
    def _show_duplicates(self):
        """Zeigt nur Items an, deren Titel mehrmals vorkommt (Normalisierung berücksichtigt)"""
        # Zähle Vorkommen jedes normalisierten Titels
        title_counts = {}
        normalized_map = {}  # Map: normalized_title -> original_title
        
        for item in self.all_items:
            title = item['Titel']
            normalized = self._normalize_title(title)
            title_counts[normalized] = title_counts.get(normalized, 0) + 1
            # Speichere einen der Original-Titel für diesen normalisierten Titel
            if normalized not in normalized_map:
                normalized_map[normalized] = normalized
        
        # Finde normalisierte Titel mit mehr als einem Vorkommen
        duplicate_normalized = {normalized for normalized, count in title_counts.items() if count > 1}
        
        # Filtere Items basierend auf normalisierten Titeln
        filtered = [item for item in self.all_items if self._normalize_title(item['Titel']) in duplicate_normalized]
        
        # Sortiere und zeige die gefilterten Items
        self.filtered_items = self._sort_items(filtered)
        self._update_table()
        
        # Suchfeld zurücksetzen
        self.search_entry.delete(0, tk.END)
        
        self.status_label.config(text=f"Doppelfilter: {len(self.filtered_items)} doppelte Einträge")
    
    def _set_position(self):
        """Setzt die Position für alle markierten Items"""
        selected = self._get_selected_items()
        if not selected:
            messagebox.showwarning("Position setzen", "Bitte mindestens ein Item markieren!")
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Position setzen")
        dialog.transient(self.root)
        dialog.update_idletasks()
        dialog.grab_set()
        
        pos_var = tk.StringVar()
        
        ttk.Label(dialog, text=f"Position für {len(selected)} Item(s) setzen:").pack(pady=10, padx=10)
        
        # Dropdown (Combobox) für Position 1-21 mit Namen (manuelle Eingabe möglich)
        pos_values = [NO_POSITION_ENTRY] + [f"{pos['id']} - {pos['name']}" for pos in self.positions]
        combo = ttk.Combobox(
            dialog,
            textvariable=pos_var,
            values=pos_values,
            state='normal',
            width=20,
            height=22  # Alle 22 Einträge anzeigen (inkl. "Keine Position")
        )
        combo.pack(pady=5, padx=10)
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10, padx=10, fill=tk.X)
        
        def save():
            new_pos = pos_var.get()
            if new_pos:
                try:
                    # Extrahiere die ID aus dem Format "X - Name"
                    new_pos_int = int(new_pos.split('-')[0].strip())
                    if new_pos_int == 0:
                        # "Keine Position" gewählt: Position löschen (NULL setzen)
                        new_value = None
                        status_text = f"Position für {len(selected)} Items gelöscht"
                    else:
                        # Plausicheck: 1-21
                        if new_pos_int < 1 or new_pos_int > 21:
                            messagebox.showwarning("Fehler", "Position muss zwischen 1 und 21 liegen!")
                            return
                        new_value = new_pos_int
                        status_text = f"Position für {len(selected)} Items auf {new_pos_int} gesetzt"
                    # Transaktion
                    self.conn.autocommit = False
                    for item in selected:
                        update_sql = f"UPDATE {self.credentials['table']} SET woimladen = %s WHERE id = %s"
                        self.cursor.execute(update_sql, (new_value, item['id']))
                    self.conn.commit()
                    self.conn.autocommit = True
                    dialog.destroy()
                    self._refresh_data()
                    self.status_label.config(text=status_text)
                except ValueError:
                    messagebox.showwarning("Fehler", "Bitte eine gültige Position auswählen!")
                except Exception as e:
                    self.conn.rollback()
                    self.conn.autocommit = True
                    messagebox.showerror("Fehler", f"Speichern fehlgeschlagen: {e}")
            else:
                dialog.destroy()
        
        ttk.Button(btn_frame, text="Speichern", command=save).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Abbrechen", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        dialog.bind('<Return>', lambda e: save())
        dialog.bind('<Escape>', lambda e: dialog.destroy())
        
        dialog.wait_window()
    
    def _set_position_single(self, item):
        """Setzt die Position für ein einzelnes Item (wird bei Doppelklick auf eine Zeile aufgerufen)"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Position setzen")
        dialog.transient(self.root)
        dialog.update_idletasks()
        dialog.grab_set()
        
        pos_var = tk.StringVar()
        
        # Aktuelle Position als Initialwert
        current_pos = item.get('woimladen', '') or ''
        if current_pos:
            try:
                current_pos_int = int(current_pos)
                for pos in self.positions:
                    if pos['id'] == current_pos_int:
                        pos_var.set(f"{pos['id']} - {pos['name']}")
                        break
            except (ValueError, TypeError):
                pass
        if not pos_var.get():
            # Keine Position gesetzt -> "Keine Position" vorselektieren
            pos_var.set(NO_POSITION_ENTRY)
        
        ttk.Label(dialog, text=f"Position für '{item['Titel']}' setzen:").pack(pady=10, padx=10)
        
        # Dropdown (Combobox) für Position 1-21 mit Namen
        pos_values = [NO_POSITION_ENTRY] + [f"{pos['id']} - {pos['name']}" for pos in self.positions]
        combo = ttk.Combobox(
            dialog,
            textvariable=pos_var,
            values=pos_values,
            state='normal',
            width=20,
            height=22  # Alle 22 Einträge anzeigen (inkl. "Keine Position")
        )
        combo.pack(pady=5, padx=10)
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10, padx=10, fill=tk.X)
        
        def save():
            new_pos = pos_var.get()
            if new_pos:
                try:
                    # Extrahiere die ID aus dem Format "X - Name"
                    new_pos_int = int(new_pos.split('-')[0].strip())
                    if new_pos_int == 0:
                        # "Keine Position" gewählt: Position löschen (NULL setzen)
                        new_value = None
                        status_text = f"Position für '{item['Titel']}' gelöscht"
                    else:
                        # Plausicheck: 1-21
                        if new_pos_int < 1 or new_pos_int > 21:
                            messagebox.showwarning("Fehler", "Position muss zwischen 1 und 21 liegen!")
                            return
                        new_value = new_pos_int
                        status_text = f"Position für '{item['Titel']}' auf {new_pos_int} gesetzt"
                    update_sql = f"UPDATE {self.credentials['table']} SET woimladen = %s WHERE id = %s"
                    self.cursor.execute(update_sql, (new_value, item['id']))
                    self.conn.commit()
                    dialog.destroy()
                    self._refresh_data()
                    self.status_label.config(text=status_text)
                except ValueError:
                    messagebox.showwarning("Fehler", "Bitte eine gültige Position auswählen!")
                except Exception as e:
                    self.conn.rollback()
                    messagebox.showerror("Fehler", f"Speichern fehlgeschlagen: {e}")
            else:
                dialog.destroy()
        
        ttk.Button(btn_frame, text="Speichern", command=save).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Abbrechen", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        dialog.bind('<Return>', lambda e: save())
        dialog.bind('<Escape>', lambda e: dialog.destroy())
        
        dialog.wait_window()
    
    def _set_aktiv(self):
        """Setzt den Aktiv-Status für alle markierten Items (1-3)"""
        selected = self._get_selected_items()
        if not selected:
            messagebox.showwarning("Aktiv ändern", "Bitte mindestens ein Item markieren!")
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Aktiv-Status setzen")
        dialog.transient(self.root)
        dialog.update_idletasks()
        dialog.grab_set()
        
        aktiv_var = tk.StringVar()
        
        ttk.Label(dialog, text=f"Aktiv für {len(selected)} Item(s) setzen:").pack(pady=10, padx=10)
        
        # Dropdown (Combobox) für Aktiv 1-3
        combo = ttk.Combobox(
            dialog,
            textvariable=aktiv_var,
            values=['1', '2', '3'],
            state='normal',
            width=5
        )
        combo.pack(pady=5, padx=10)
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10, padx=10, fill=tk.X)
        
        def save():
            new_aktiv = aktiv_var.get()
            if new_aktiv:
                try:
                    new_aktiv_int = int(new_aktiv)
                    # Plausicheck: 1-3
                    if new_aktiv_int < 1 or new_aktiv_int > 3:
                        messagebox.showwarning("Fehler", "Aktiv muss zwischen 1 und 3 liegen!")
                        return
                    # Transaktion
                    self.conn.autocommit = False
                    for item in selected:
                        update_sql = f"UPDATE {self.credentials['table']} SET Aktiv = %s WHERE id = %s"
                        self.cursor.execute(update_sql, (new_aktiv_int, item['id']))
                    self.conn.commit()
                    self.conn.autocommit = True
                    dialog.destroy()
                    self._refresh_data()
                    self.status_label.config(text=f"Aktiv für {len(selected)} Items auf {new_aktiv_int} gesetzt")
                except ValueError:
                    messagebox.showwarning("Fehler", "Bitte eine gültige Zahl eingeben!")
                except Exception as e:
                    self.conn.rollback()
                    self.conn.autocommit = True
                    messagebox.showerror("Fehler", f"Speichern fehlgeschlagen: {e}")
            else:
                dialog.destroy()
        
        ttk.Button(btn_frame, text="Speichern", command=save).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Abbrechen", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        dialog.bind('<Return>', lambda e: save())
        dialog.bind('<Escape>', lambda e: dialog.destroy())
        
        dialog.wait_window()
    
    def _show_position_assignment_dialog(self):
        """Zeigt Dialog zum Auswählen einer Position für die Zuweisung"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Position zuweisen")
        dialog.transient(self.root)
        dialog.update_idletasks()
        dialog.grab_set()
        
        # Fenstergröße anpassen, um alle 21 Einträge in 2 Spalten anzuzeigen
        dialog_height = min(500, self.root.winfo_screenheight() - 100)
        dialog_width = min(600, self.root.winfo_screenwidth() - 100)
        dialog.geometry(f"{dialog_width}x{dialog_height}")
        
        # Variable für ausgewählte Position
        selected_position = tk.IntVar(value=0)
        
        ttk.Label(dialog, text="Wählen Sie eine Position aus:").pack(pady=10, padx=10)
        
        # Radiobuttons für jede Position - in 2 Spalten aufgeteilt
        radio_frame = ttk.Frame(dialog)
        radio_frame.pack(pady=5, padx=10, fill=tk.BOTH, expand=True)
        
        # 2 Spalten für Radiobuttons (11 links, 10 rechts)
        left_column = ttk.Frame(radio_frame)
        left_column.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        right_column = ttk.Frame(radio_frame)
        right_column.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        # Radiobutton zum Löschen der Position (woimladen = NULL)
        ttk.Radiobutton(
            left_column,
            variable=selected_position,
            value=-1,
            text="Keine Position (löschen)"
        ).pack(anchor=tk.W, pady=2, padx=5)
        
        # Radiobuttons aufteilen: erste 11 in linke Spalte, restliche in rechte
        for i, pos in enumerate(self.positions):
            if i < 11:
                rb = ttk.Radiobutton(
                    left_column,
                    variable=selected_position,
                    value=pos['id'],
                    text=f"{pos['id']} - {pos['name']}"
                )
                rb.pack(anchor=tk.W, pady=2, padx=5)
            else:
                rb = ttk.Radiobutton(
                    right_column,
                    variable=selected_position,
                    value=pos['id'],
                    text=f"{pos['id']} - {pos['name']}"
                )
                rb.pack(anchor=tk.W, pady=2, padx=5)
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10, padx=10, fill=tk.X)
        
        def open_detail():
            pos_id = selected_position.get()
            if pos_id == 0:
                messagebox.showwarning("Position zuweisen", "Bitte wählen Sie eine Position aus!")
                return
            
            if pos_id == -1:
                # "Keine Position": Detailansicht zum Entfernen von Positionen öffnen
                dialog.destroy()
                self._show_position_detail_dialog(None, "Keine Position")
                return
            
            # Finde Positionsname
            pos_name = ""
            for p in self.positions:
                if p['id'] == pos_id:
                    pos_name = p['name']
                    break
            
            dialog.destroy()
            self._show_position_detail_dialog(pos_id, pos_name)
        
        ttk.Button(btn_frame, text="Kategorie zuweisen", command=open_detail).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="schließen", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        dialog.bind('<Return>', lambda e: open_detail())
        dialog.bind('<Escape>', lambda e: dialog.destroy())
        
        dialog.wait_window()
    
    def _show_position_detail_dialog(self, position_id, position_name):
        """Zeigt Detailfenster für eine Position mit Items, die dieser Position zugewiesen sind oder zugewiesen werden können"""
        detail_dialog = tk.Toplevel(self.root)
        if position_id is None:
            detail_dialog.title("Keine Position (Position löschen)")
        else:
            detail_dialog.title(f"Position {position_id} - {position_name}")
        detail_dialog.transient(self.root)
        detail_dialog.update_idletasks()
        detail_dialog.grab_set()
        
        # Fenstergröße anpassen, um alle 21 Einträge anzuzeigen (ca. 25px pro Zeile + Header)
        dialog_height = min(700, self.root.winfo_screenheight() - 100)
        dialog_width = min(800, self.root.winfo_screenwidth() - 100)
        detail_dialog.geometry(f"{dialog_width}x{dialog_height}")
        
        # State im Dialog speichern
        detail_dialog.position_id = position_id
        detail_dialog.items_frame = None
        # Bei "Keine Position" direkt alle Einträge zeigen, damit Positionen entfernt werden können
        detail_dialog.mode_var = tk.StringVar(value='all' if position_id is None else 'current')
        detail_dialog.filter_var = tk.StringVar()
        
        # Hauptframe
        main_frame = ttk.Frame(detail_dialog, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Filterbereich
        filter_frame = ttk.Frame(main_frame)
        filter_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(filter_frame, text="Filter:").pack(side=tk.LEFT, padx=5)
        filter_entry = ttk.Entry(filter_frame, textvariable=detail_dialog.filter_var, width=40)
        filter_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        filter_entry.bind('<KeyRelease>', lambda e: self._refresh_dialog_items(detail_dialog))
        
        # Modus-Buttons
        ttk.Button(filter_frame, text="Null-Einträge anzeigen", 
                   command=lambda: detail_dialog.mode_var.set('null')).pack(side=tk.LEFT, padx=5)
        ttk.Button(filter_frame, text="Alle Einträge anzeigen", 
                   command=lambda: detail_dialog.mode_var.set('all')).pack(side=tk.LEFT, padx=5)
        
        # Trace Modus-Änderung
        def on_mode_change(*args):
            self._refresh_dialog_items(detail_dialog)
        
        detail_dialog.mode_var.trace_add('write', on_mode_change)
        
        # Items Frame mit Scrollbar
        items_container = ttk.Frame(main_frame)
        items_container.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Canvas für scrollbare Items
        items_canvas = tk.Canvas(items_container)
        items_scrollbar = ttk.Scrollbar(items_container, orient=tk.VERTICAL, command=items_canvas.yview)
        items_frame = ttk.Frame(items_canvas)
        
        items_frame.bind(
            "<Configure>",
            lambda e: items_canvas.configure(scrollregion=items_canvas.bbox("all"))
        )
        
        items_canvas.create_window((0, 0), window=items_frame, anchor="nw")
        items_canvas.configure(yscrollcommand=items_scrollbar.set)
        
        items_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        items_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Mausrad-Scrolling direkt am Canvas binden
        def on_mousewheel(event):
            items_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            return "break"  # Verhindert weitere Event-Propagation
        
        items_canvas.bind('<MouseWheel>', on_mousewheel)
        
        # Referenz auf items_frame speichern
        detail_dialog.items_frame = items_frame
        
        # Buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(btn_frame, text="Schließen", command=detail_dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        # Anfangs laden: Items mit dieser Position
        self._refresh_dialog_items(detail_dialog)
        
        detail_dialog.bind('<Escape>', lambda e: detail_dialog.destroy())
        detail_dialog.wait_window()
    
    def _refresh_dialog_items(self, dialog):
        """Aktualisiert die Items-Liste im Detailfenster basierend auf dem Dialog-State"""
        position_id = dialog.position_id
        mode = dialog.mode_var.get()
        filter_text = dialog.filter_var.get()
        items_frame = dialog.items_frame
        
        # Alle Items aus der Hauptdatenbank laden
        all_db_items = self.all_items
        
        # Filter je nach Modus
        if mode == 'current':
            # Nur Items mit dieser Position
            filtered_items = [
                item for item in all_db_items
                if self._position_value(item.get('woimladen')) == position_id
            ]
        elif mode == 'null':
            # Nur Items mit NULL Position
            filtered_items = [item for item in all_db_items if item.get('woimladen') is None or item.get('woimladen') == '']
        else:  # 'all'
            filtered_items = all_db_items.copy()
        
        # Textfilter anwenden
        if filter_text:
            filtered_items = [
                item for item in filtered_items
                if filter_text.lower() in item['Titel'].lower()
            ]
        
        # Frame leeren
        for widget in items_frame.winfo_children():
            widget.destroy()
        
        # Header Zeile
        header_frame = ttk.Frame(items_frame)
        header_frame.pack(fill=tk.X, pady=2)
        
        ttk.Label(header_frame, text="ID", width=5, relief=tk.RAISED, anchor=tk.W).pack(side=tk.LEFT, padx=2)
        ttk.Label(header_frame, text="Titel", width=30, relief=tk.RAISED, anchor=tk.W).pack(side=tk.LEFT, padx=2)
        ttk.Label(header_frame, text="Menge", width=10, relief=tk.RAISED, anchor=tk.W).pack(side=tk.LEFT, padx=2)
        ttk.Label(header_frame, text="Aktiv", width=10, relief=tk.RAISED, anchor=tk.W).pack(side=tk.LEFT, padx=2)
        ttk.Label(header_frame, text="Aktion", width=10, relief=tk.RAISED, anchor=tk.W).pack(side=tk.LEFT, padx=2)
        
        # Items anzeigen
        for item in filtered_items:
            item_frame = ttk.Frame(items_frame)
            item_frame.pack(fill=tk.X, pady=1)
            
            # ID
            ttk.Label(item_frame, text=str(item['id']), width=5, anchor=tk.W).pack(side=tk.LEFT, padx=2)
            
            # Titel
            ttk.Label(item_frame, text=item['Titel'], width=30, anchor=tk.W).pack(side=tk.LEFT, padx=2)
            
            # Menge
            ttk.Label(item_frame, text=item['Menge'] or '', width=10, anchor=tk.W).pack(side=tk.LEFT, padx=2)
            
            # Aktiv
            aktiv_text = "Aktiv" if item.get('Aktiv') else "Inaktiv"
            ttk.Label(item_frame, text=aktiv_text, width=10, anchor=tk.W).pack(side=tk.LEFT, padx=2)
            
            # Aktion-Button
            action_frame = ttk.Frame(item_frame)
            action_frame.pack(side=tk.LEFT, padx=2)
            
            if position_id is None:
                # Ansicht "Keine Position": Items mit Position können diese per ✗ verlieren
                if self._position_value(item.get('woimladen')) is not None:
                    ttk.Button(
                        action_frame,
                        text="✗",
                        command=lambda i=item['id'], d=dialog: self._remove_position_from_item(i, position_id, d)
                    ).pack()
                else:
                    ttk.Label(action_frame, text="-", width=2).pack()
            else:
                item_has_position = self._position_value(item.get('woimladen')) == position_id

                if item_has_position:
                    # Rotes Kreuz zum Entfernen
                    ttk.Button(
                        action_frame,
                        text="✗",
                        command=lambda i=item['id'], d=dialog: self._remove_position_from_item(i, position_id, d)
                    ).pack()
                else:
                    # Grüner + Button zum Zuweisen
                    ttk.Button(
                        action_frame,
                        text="➕",
                        command=lambda i=item['id'], d=dialog: self._assign_position_to_item(i, position_id, d)
                    ).pack()
    
    def _assign_position_to_item(self, item_id, position_id, dialog):
        """Weist einem Item eine Position zu"""
        try:
            update_sql = f"UPDATE {self.credentials['table']} SET woimladen = %s WHERE id = %s"
            self.cursor.execute(update_sql, (position_id, item_id))
            self.conn.commit()
            
            # Nur das betroffene Item in all_items aktualisieren (Performance-Optimierung)
            for item in self.all_items:
                if item['id'] == item_id:
                    item['woimladen'] = position_id
                    break
            
            # Dialog aktualisieren (verwendet self.all_items direkt)
            if dialog and dialog.winfo_exists():
                self._refresh_dialog_items(dialog)
            
            self.status_label.config(text=f"Position {position_id} zugewiesen an Item {item_id}")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Fehler", f"Zuweisung fehlgeschlagen: {e}")
    
    def _remove_position_from_item(self, item_id, position_id, dialog):
        """Entfernt Position von einem Item (setzt auf NULL)"""
        try:
            update_sql = f"UPDATE {self.credentials['table']} SET woimladen = NULL WHERE id = %s"
            self.cursor.execute(update_sql, (item_id,))
            self.conn.commit()
            
            # Nur das betroffene Item in all_items aktualisieren (Performance-Optimierung)
            for item in self.all_items:
                if item['id'] == item_id:
                    item['woimladen'] = None
                    break
            
            # Dialog aktualisieren (verwendet self.all_items direkt)
            if dialog and dialog.winfo_exists():
                self._refresh_dialog_items(dialog)
            
            self.status_label.config(text=f"Position von Item {item_id} entfernt")
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Fehler", f"Entfernen fehlgeschlagen: {e}")
    
    def _show_merge_dialog(self, items):
        """Zeigt Dialog zum Auswählen des zu behaltenden Items beim Merge"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Item zum Behalten auswählen")
        dialog.transient(self.root)
        dialog.update_idletasks()
        dialog.grab_set()
        
        keep_item_var = tk.IntVar(value=-1)
        
        ttk.Label(dialog, text="Welches Item soll behalten werden?").pack(pady=10, padx=10)
        
        # Frame mit Canvas für scrollbare Radiobuttons
        radio_frame = ttk.Frame(dialog)
        radio_frame.pack(pady=5, padx=10, fill=tk.BOTH, expand=True)
        
        radio_canvas = tk.Canvas(radio_frame)
        radio_scrollbar = ttk.Scrollbar(radio_frame, orient=tk.VERTICAL, command=radio_canvas.yview)
        radio_inner_frame = ttk.Frame(radio_canvas)
        
        radio_inner_frame.bind(
            "<Configure>",
            lambda e: radio_canvas.configure(scrollregion=radio_canvas.bbox("all"))
        )
        
        radio_canvas.create_window((0, 0), window=radio_inner_frame, anchor="nw")
        radio_canvas.configure(yscrollcommand=radio_scrollbar.set)
        
        radio_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        radio_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Mausrad-Scrolling direkt am Canvas binden
        def on_mousewheel_merge(event):
            radio_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            return "break"
        
        radio_canvas.bind('<MouseWheel>', on_mousewheel_merge)
        
        # Radiobuttons für jedes Item
        for i, item in enumerate(items):
            rb = ttk.Radiobutton(
                radio_inner_frame,
                variable=keep_item_var,
                value=i,
                text=f"{item['Titel']} (ID: {item['id']}, Anzahl: {item['Wieoft']}, letztes Datum: {item['LastUsed']})"
            )
            rb.pack(anchor=tk.W, pady=2, padx=5)
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10, padx=10, fill=tk.X)
        
        ttk.Button(btn_frame, text="OK", command=lambda: self._on_merge_dialog_ok(dialog, keep_item_var, items)).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Abbrechen", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        dialog.bind('<Return>', lambda e: self._on_merge_dialog_ok(dialog, keep_item_var, items))
        dialog.bind('<Escape>', lambda e: dialog.destroy())
        
        dialog.wait_window()
        
        # Return None if cancelled
        if keep_item_var.get() == -1:
            return None
        
        keep_idx = keep_item_var.get()
        keep_item = items[keep_idx]
        merge_items = items[:keep_idx] + items[keep_idx+1:]
        
        return {'keep_item': keep_item, 'merge_items': merge_items}
    
    def _on_merge_dialog_ok(self, dialog, keep_item_var, items):
        """Callback für OK-Button im Merge-Dialog"""
        dialog.destroy()

    def _merge_items(self):
        """Führt markierte Items zusammen"""
        selected = self._get_selected_items()
        if len(selected) < 2:
            messagebox.showwarning("Merge", "Bitte mindestens 2 Items zum Mergen markieren!")
            return
        
        # Dialog mit Radiobuttons: Welches Item bleibt?
        result = self._show_merge_dialog(selected)
        if not result:
            return  # Abgebrochen
        
        keep_item = result['keep_item']
        merge_items = result['merge_items']
        
        # Berechne neue Werte
        new_count = keep_item['Wieoft']
        new_last_used = keep_item['LastUsed']
        
        for item in merge_items:
            new_count += item['Wieoft']
            # Übernehme das neueste Datum
            if item['LastUsed'] and (not new_last_used or item['LastUsed'] > new_last_used):
                new_last_used = item['LastUsed']
        
        # Bestätigung
        if not messagebox.askyesno(
            "Merge bestätigen",
            f"Soll '{keep_item['Titel']}' behalten werden?\n"
            f"Neue Anzahl: {new_count}\n"
            f"Neues Datum: {new_last_used}\n\n"
            f"Folgende Items werden gelöscht:\n"
            + "\n".join([f"- {item['Titel']} (ID: {item['id']})" for item in merge_items])
        ):
            return
        
        # Transaktion starten
        try:
            self.conn.autocommit = False
            
            # Keep-Item aktualisieren
            update_sql = f"""
                UPDATE {self.credentials['table']} 
                SET Wieoft = %s, LastUsed = %s 
                WHERE id = %s
            """
            self.cursor.execute(update_sql, (new_count, new_last_used, keep_item['id']))
            
            # Andere Items löschen
            delete_ids = [item['id'] for item in merge_items]
            delete_sql = f"DELETE FROM {self.credentials['table']} WHERE id IN ({','.join(['%s']*len(delete_ids))})"
            self.cursor.execute(delete_sql, delete_ids)
            
            self.conn.commit()
            self.conn.autocommit = True
            
            # Auswahl zurücksetzen und neu laden
            self.selected_ids = set()
            self._refresh_data()
            self.status_label.config(text=f"Merge erfolgreich! {len(merge_items)} Items gelöscht, '{keep_item['Titel']}' aktualisiert")
            messagebox.showinfo("Erfolg", "Merge erfolgreich durchgeführt!")
            
        except mysql.connector.Error as e:
            self.conn.rollback()
            self.conn.autocommit = True
            messagebox.showerror("Fehler", f"Merge fehlgeschlagen: {e}")
    
    def _delete_items(self):
        """Löscht markierte Items"""
        selected = self._get_selected_items()
        if not selected:
            return
        
        titles = [item['Titel'] for item in selected]
        if not messagebox.askyesno(
            "Löschen bestätigen",
            f"Sollen folgende Items wirklich gelöscht werden?\n\n"
            + "\n".join([f"- {t} (ID: {item['id']})" for item, t in zip(selected, titles)])
        ):
            return
        
        try:
            delete_ids = [item['id'] for item in selected]
            delete_sql = f"DELETE FROM {self.credentials['table']} WHERE id IN ({','.join(['%s']*len(delete_ids))})"
            self.cursor.execute(delete_sql, delete_ids)
            self.conn.commit()
            
            self.selected_ids = set()
            self._refresh_data()
            self.status_label.config(text=f"{len(selected)} Items gelöscht")
            messagebox.showinfo("Erfolg", f"{len(selected)} Items gelöscht!")
            
        except mysql.connector.Error as e:
            self.conn.rollback()
            messagebox.showerror("Fehler", f"Löschen fehlgeschlagen: {e}")
    
    def _rename_item(self):
        """Bennt ein Item um"""
        selected = self._get_selected_items()
        if len(selected) != 1:
            messagebox.showwarning("Umbenennen", "Bitte genau ein Item zum Umbenennen markieren!")
            return
        
        item = selected[0]
        new_title = simpledialog.askstring(
            "Umbenennen",
            f"Neuer Name für '{item['Titel']}':",
            parent=self.root,
            initialvalue=item['Titel']
        )
        
        if not new_title or new_title == item['Titel']:
            return
        
        try:
            update_sql = f"UPDATE {self.credentials['table']} SET Titel = %s WHERE id = %s"
            self.cursor.execute(update_sql, (new_title, item['id']))
            self.conn.commit()
            
            self._refresh_data()
            self.status_label.config(text=f"Item {item['id']} in '{new_title}' umbenannt")
            messagebox.showinfo("Erfolg", "Item umbenannt!")
            
        except mysql.connector.Error as e:
            self.conn.rollback()
            messagebox.showerror("Fehler", f"Umbenennen fehlgeschlagen: {e}")
    
    def run(self):
        """Startet die Anwendung"""
        self.root.mainloop()
    
    def __del__(self):
        """Schließt die Datenbankverbindung"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()


def main():
    root = tk.Tk()
    app = DBAdmin(root)
    app.run()


if __name__ == "__main__":
    main()
