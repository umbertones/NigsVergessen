#!/usr/bin/env python3
"""
Datenbank-Administrations-Tool für Nigsvergessen Einkaufsliste
Liest Credentials aus .ht_cred.php und bietet Tkinter-GUI für:
- Anzeige aller Einträge (ID, Titel, Anzahl, letzter Einkauf, Menge, Status, Position)
- Subtext-Suche
- Markieren mehrerer Items
- Sortieren durch Klick auf Spaltenüberschrift
- Merge: mehrere Items zusammenführen (Anzahl addieren, letztes Datum übernehmen)
- Umbenennen
- Löschen
- Position (woimladen) bearbeiten
- Aktiv-Status (1-3) ändern
- Doppelfilter: zeigt nur Items mit doppelten Titeln

HINWEIS für MySQL 8.4+:
Falls Fehler "Plugin 'mysql_native_password' is not loaded" auftritt:
  Lösung 1: sudo nano /etc/mysql/my.cnf -> unter [mysqld] hinzufügen: load_plugin=mysql_native_password
            dann: sudo systemctl restart mysql
  Lösung 2: mysql -u root -p
            ALTER USER 'nigsvg'@'localhost' IDENTIFIED WITH caching_sha2_password BY '<DEIN-PASSWORT>';
"""

import re
import sys
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import mysql.connector


class DBAdmin:
    def __init__(self, root):
        self.root = root
        self.root.title("Nigsvergessen DB Admin")
        self.root.geometry("1200x600")

        # Credentials aus PHP-Datei lesen
        self.credentials = self._read_php_credentials()

        # Variablen
        self.conn = None
        self.cursor = None
        self.selected_ids = set()
        self.all_items = []
        self.filtered_items = []
        self.sort_column = 'Position'
        self.sort_order = 'ASC'

        # GUI aufbauen
        self._create_widgets()

        # Datenbankverbindung und Daten laden
        self._connect_db()
        self.load_data()

    def _read_php_credentials(self):
        php_file = "/var/www/html/nigsvergessen/.ht_cred.php"
        creds = {}
        with open(php_file, 'r') as f:
            content = f.read()
            creds['host'] = re.search(r"\$dbserver\s*=\s*'([^']+)'", content).group(1)
            creds['database'] = re.search(r"\$database\s*=\s*'([^']+)'", content).group(1)
            creds['table'] = re.search(r"\$table\s*=\s*'([^']+)'", content).group(1)
            creds['user'] = re.search(r"\$user\s*=\s*'([^']+)'", content).group(1)
            creds['password'] = re.search(r"\$pw\s*=\s*'([^']+)'", content).group(1)
        return creds

    def _connect_db(self):
        try:
            self.conn = mysql.connector.connect(
                host=self.credentials['host'],
                user=self.credentials['user'],
                password=self.credentials['password'],
                database=self.credentials['database']
            )
            self.cursor = self.conn.cursor(dictionary=True)
        except mysql.connector.Error as e:
            error_msg = str(e)
            if "mysql_native_password" in error_msg and "not loaded" in error_msg:
                msg = (
                    "MySQL 8.4+ Fehler: Der Benutzer verwendet 'mysql_native_password', aber das Plugin ist nicht geladen.\n\n"
                    "Lösung 1 (empfohlen):\n"
                    "  Führe als root aus:\n"
                    "    sudo nano /etc/mysql/my.cnf\n"
                    "    Füge unter [mysqld] hinzu: load_plugin=mysql_native_password\n"
                    "    Dann: sudo systemctl restart mysql\n\n"
                    "Lösung 2:\n"
                    "  Ändere den Benutzer auf caching_sha2_password:\n"
                    "    sudo mysql -u root -p\n"
                    "    ALTER USER 'nigsvg'@'localhost' IDENTIFIED WITH caching_sha2_password BY '<DEIN-PASSWORT>'"
                )
                messagebox.showerror("Datenbankfehler", msg)
            else:
                messagebox.showerror("Datenbankfehler", f"Verbindung fehlgeschlagen: {e}")
            self.root.destroy()
            sys.exit(1)

    def load_data(self, filter_text=""):
        try:
            query = f"SELECT id, Titel, Menge, Aktiv, LastUsed, Wieoft, woimladen FROM {self.credentials['table']} ORDER BY Titel ASC"
            self.cursor.execute(query)
            self.all_items = self.cursor.fetchall()
            self._filter_and_sort_data(filter_text)
        except mysql.connector.Error as e:
            messagebox.showerror("Datenbankfehler", f"Fehler beim Laden: {e}")

    def _filter_and_sort_data(self, filter_text=""):
        if not filter_text:
            filtered = self.all_items
        else:
            filtered = [item for item in self.all_items if filter_text.lower() in item['Titel'].lower()]
        self.filtered_items = self._sort_items(filtered)
        self._update_table()

    def _sort_items(self, items):
        if not items:
            return items
        col_map = {'id': 'id', 'Titel': 'Titel', 'Anzahl': 'Wieoft', 'Letzter Einkauf': 'LastUsed', 'Menge': 'Menge', 'Status': 'Aktiv', 'Position': 'woimladen'}
        col = col_map.get(self.sort_column, 'Titel')
        reverse = (self.sort_order == 'DESC')
        if col == 'Aktiv':
            return sorted(items, key=lambda x: x[col], reverse=reverse)
        if col == 'LastUsed':
            return sorted(items, key=lambda x: x[col] if x[col] else '0000-00-00', reverse=reverse)
        if col == 'woimladen':
            # Sortiere nach Position: 1-21, dann NULL-Werte am Ende
            return sorted(items, key=lambda x: (x[col] is None, x[col] if x[col] is not None else 0), reverse=reverse)
        return sorted(items, key=lambda x: x[col] if x[col] is not None else '', reverse=reverse)

    def _sort_column(self, col):
        col_map = {'id': 'id', 'Titel': 'Titel', 'Anzahl': 'Anzahl', 'Letzter Einkauf': 'Letzter Einkauf', 'Menge': 'Menge', 'Status': 'Status', 'Position': 'Position'}
        actual_col = col_map.get(col, 'Titel')
        if actual_col == self.sort_column:
            self.sort_order = 'DESC' if self.sort_order == 'ASC' else 'ASC'
        else:
            self.sort_column = actual_col
            self.sort_order = 'ASC'
        self._filter_and_sort_data(self.search_entry.get())
        self._update_sort_arrows()

    def _update_sort_arrows(self):
        for col in self.tree["columns"]:
            arrow = " ↓" if col == self.sort_column and self.sort_order == 'DESC' else " ↑" if col == self.sort_column and self.sort_order == 'ASC' else ""
            self.tree.heading(col, text=col + arrow)

    def _update_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for item in self.filtered_items:
            is_selected = item['id'] in self.selected_ids
            tags = ('selected',) if is_selected else ()
            position = item.get('woimladen', '') or ''
            # Farblich markieren, wenn Position NULL/leer ist
            if not position:
                tags = tags + ('null_position',)
            self.tree.insert('', 'end', iid=item['id'], values=(item['id'], item['Titel'], item['Wieoft'], item['LastUsed'], item['Menge'], "Aktiv" if item['Aktiv'] else "Inaktiv", position), tags=tags)
        for item_id in self.selected_ids:
            if item_id in [item['id'] for item in self.filtered_items]:
                self.tree.selection_add(item_id)

    def _create_widgets(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=5)
        ttk.Label(search_frame, text="Suche (Subtext):").pack(side=tk.LEFT, padx=5)
        self.search_entry = ttk.Entry(search_frame, width=50)
        self.search_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        self.search_entry.bind('<KeyRelease>', self._on_search)
        ttk.Button(search_frame, text="Suche", command=self._apply_search).pack(side=tk.LEFT, padx=5)
        ttk.Button(search_frame, text="Zurücksetzen", command=self._reset_search).pack(side=tk.LEFT, padx=5)

        table_frame = ttk.Frame(main_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        columns = ('id', 'Titel', 'Anzahl', 'Letzter Einkauf', 'Menge', 'Status', 'Position')
        tree_container = ttk.Frame(table_frame)
        tree_container.pack(fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(tree_container, orient=tk.VERTICAL)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree = ttk.Treeview(tree_container, columns=columns, show='headings', selectmode='extended', yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.tree.yview)
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self._sort_column(c))
            width = 80 if col == 'Position' else (300 if col == 'Titel' else 100)
            self.tree.column(col, width=width, anchor=tk.W)
        self.tree.bind('<<TreeviewSelect>>', self._on_select)
        self.tree.bind('<Double-1>', self._on_cell_double_click)
        self._update_sort_arrows()

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=10)
        ttk.Button(button_frame, text="Merge markierte Items", command=self._merge_items, state=tk.DISABLED).pack(side=tk.LEFT, padx=(0, 5))
        self.merge_btn = button_frame.winfo_children()[-1]
        ttk.Button(button_frame, text="Markierte löschen", command=self._delete_items, state=tk.DISABLED).pack(side=tk.LEFT, padx=0)
        self.delete_btn = button_frame.winfo_children()[-1]
        ttk.Button(button_frame, text="Item umbenennen", command=self._rename_item, state=tk.DISABLED).pack(side=tk.LEFT, padx=0)
        self.rename_btn = button_frame.winfo_children()[-1]
        ttk.Button(button_frame, text="Doppelfilter", command=self._show_duplicates).pack(side=tk.LEFT, padx=0)
        ttk.Button(button_frame, text="Setze Position", command=self._set_position, state=tk.DISABLED).pack(side=tk.LEFT, padx=0)
        self.set_pos_btn = button_frame.winfo_children()[-1]
        ttk.Button(button_frame, text="Aktiv ändern", command=self._set_aktiv, state=tk.DISABLED).pack(side=tk.LEFT, padx=0)
        self.set_aktiv_btn = button_frame.winfo_children()[-1]
        ttk.Button(button_frame, text="Aktualisieren", command=self._refresh_data).pack(side=tk.RIGHT, padx=5)

        self.status_label = ttk.Label(main_frame, text="Bereit")
        self.status_label.pack(fill=tk.X, pady=5)
        self.tree.tag_configure('selected', background='#e0e0ff')
        self.tree.tag_configure('null_position', background='#ffcccc', foreground='black')

    def _on_search(self, event=None):
        self._filter_and_sort_data(self.search_entry.get())

    def _apply_search(self):
        self._filter_and_sort_data(self.search_entry.get())

    def _reset_search(self):
        self.search_entry.delete(0, tk.END)
        self._filter_and_sort_data("")

    def _refresh_data(self):
        self.load_data(self.search_entry.get())
        self.status_label.config(text=f"{len(self.all_items)} Einträge geladen")
        self._update_sort_arrows()

    def _on_select(self, event=None):
        selected = self.tree.selection()
        self.selected_ids = set()
        for item_id in selected:
            self.selected_ids.add(int(item_id))
        count = len(self.selected_ids)
        self.merge_btn.config(state=tk.NORMAL if count > 1 else tk.DISABLED)
        self.delete_btn.config(state=tk.NORMAL if count > 0 else tk.DISABLED)
        self.rename_btn.config(state=tk.NORMAL if count == 1 else tk.DISABLED)
        self.set_pos_btn.config(state=tk.NORMAL if count > 0 else tk.DISABLED)
        self.set_aktiv_btn.config(state=tk.NORMAL if count > 0 else tk.DISABLED)
        self.status_label.config(text=f"{count} Item(s) markiert")

    def _get_selected_items(self):
        items = []
        for item in self.all_items:
            if item['id'] in self.selected_ids:
                items.append(item)
        return items

    def _on_cell_double_click(self, event):
        item = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)
        if not item or column != '#6':
            return
        item_id = int(item)
        item_data = None
        for it in self.all_items:
            if it['id'] == item_id:
                item_data = it
                break
        if not item_data:
            return
        self._edit_position(item_data)

    def _edit_position(self, item):
        dialog = tk.Toplevel(self.root)
        dialog.title("Position bearbeiten")
        dialog.transient(self.root)
        dialog.grab_set()
        current_pos = item.get('woimladen', '') or ''
        ttk.Label(dialog, text=f"Position für: {item['Titel']}").pack(pady=10, padx=10)
        pos_var = tk.StringVar()
        if current_pos:
            pos_var.set(str(current_pos))
        combo = ttk.Combobox(dialog, textvariable=pos_var, values=[str(i) for i in range(1, 22)], state='normal', width=5)
        combo.pack(pady=5, padx=10)
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10, padx=10, fill=tk.X)

        def save():
            new_pos = pos_var.get()
            if new_pos:
                try:
                    new_pos_int = int(new_pos)
                    if new_pos_int < 1 or new_pos_int > 21:
                        messagebox.showwarning("Fehler", "Position muss zwischen 1 und 21 liegen!")
                        return
                    update_sql = f"UPDATE {self.credentials['table']} SET woimladen = %s WHERE id = %s"
                    self.cursor.execute(update_sql, (new_pos_int, item['id']))
                    self.conn.commit()
                    dialog.destroy()
                    self._refresh_data()
                    self.status_label.config(text=f"Position für '{item['Titel']}' auf {new_pos_int} geändert")
                except ValueError:
                    messagebox.showwarning("Fehler", "Bitte eine gültige Zahl eingeben!")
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

    def _show_duplicates(self):
        title_counts = {}
        for item in self.all_items:
            title = item['Titel']
            title_counts[title] = title_counts.get(title, 0) + 1
        duplicate_titles = {title for title, count in title_counts.items() if count > 1}
        filtered = [item for item in self.all_items if item['Titel'] in duplicate_titles]
        self.filtered_items = self._sort_items(filtered)
        self._update_table()
        self.search_entry.delete(0, tk.END)
        self.status_label.config(text=f"Doppelfilter: {len(self.filtered_items)} doppelte Einträge")

    def _set_position(self):
        selected = self._get_selected_items()
        if not selected:
            messagebox.showwarning("Position setzen", "Bitte mindestens ein Item markieren!")
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Position setzen")
        dialog.transient(self.root)
        dialog.grab_set()
        pos_var = tk.StringVar()
        ttk.Label(dialog, text=f"Position für {len(selected)} Item(s) setzen:").pack(pady=10, padx=10)
        combo = ttk.Combobox(dialog, textvariable=pos_var, values=[str(i) for i in range(1, 22)], state='normal', width=5)
        combo.pack(pady=5, padx=10)
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10, padx=10, fill=tk.X)

        def save():
            new_pos = pos_var.get()
            if new_pos:
                try:
                    new_pos_int = int(new_pos)
                    if new_pos_int < 1 or new_pos_int > 21:
                        messagebox.showwarning("Fehler", "Position muss zwischen 1 und 21 liegen!")
                        return
                    self.conn.autocommit = False
                    for item in selected:
                        update_sql = f"UPDATE {self.credentials['table']} SET woimladen = %s WHERE id = %s"
                        self.cursor.execute(update_sql, (new_pos_int, item['id']))
                    self.conn.commit()
                    self.conn.autocommit = True
                    dialog.destroy()
                    self._refresh_data()
                    self.status_label.config(text=f"Position für {len(selected)} Items auf {new_pos_int} gesetzt")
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

    def _set_aktiv(self):
        selected = self._get_selected_items()
        if not selected:
            messagebox.showwarning("Aktiv ändern", "Bitte mindestens ein Item markieren!")
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Aktiv-Status setzen")
        dialog.transient(self.root)
        dialog.grab_set()
        aktiv_var = tk.StringVar()
        ttk.Label(dialog, text=f"Aktiv für {len(selected)} Item(s) setzen:").pack(pady=10, padx=10)
        combo = ttk.Combobox(dialog, textvariable=aktiv_var, values=['1', '2', '3'], state='normal', width=5)
        combo.pack(pady=5, padx=10)
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10, padx=10, fill=tk.X)

        def save():
            new_aktiv = aktiv_var.get()
            if new_aktiv:
                try:
                    new_aktiv_int = int(new_aktiv)
                    if new_aktiv_int < 1 or new_aktiv_int > 3:
                        messagebox.showwarning("Fehler", "Aktiv muss zwischen 1 und 3 liegen!")
                        return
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

    def _show_merge_dialog(self, items):
        dialog = tk.Toplevel(self.root)
        dialog.title("Item zum Behalten auswählen")
        dialog.transient(self.root)
        dialog.grab_set()
        keep_item_var = tk.IntVar(value=-1)
        ttk.Label(dialog, text="Welches Item soll behalten werden?").pack(pady=10, padx=10)
        frame = ttk.Frame(dialog)
        frame.pack(pady=5, padx=10, fill=tk.BOTH, expand=True)
        for i, item in enumerate(items):
            rb = ttk.Radiobutton(frame, variable=keep_item_var, value=i, text=f"{item['Titel']} (ID: {item['id']}, Anzahl: {item['Wieoft']}, letztes Datum: {item['LastUsed']})")
            rb.pack(anchor=tk.W, pady=2, padx=5)
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10, padx=10, fill=tk.X)
        ttk.Button(btn_frame, text="OK", command=lambda: self._on_merge_dialog_ok(dialog, keep_item_var, items)).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Abbrechen", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        dialog.bind('<Return>', lambda e: self._on_merge_dialog_ok(dialog, keep_item_var, items))
        dialog.bind('<Escape>', lambda e: dialog.destroy())
        dialog.wait_window()
        if keep_item_var.get() == -1:
            return None
        keep_idx = keep_item_var.get()
        keep_item = items[keep_idx]
        merge_items = items[:keep_idx] + items[keep_idx+1:]
        return {'keep_item': keep_item, 'merge_items': merge_items}

    def _on_merge_dialog_ok(self, dialog, keep_item_var, items):
        dialog.destroy()

    def _merge_items(self):
        selected = self._get_selected_items()
        if len(selected) < 2:
            messagebox.showwarning("Merge", "Bitte mindestens 2 Items zum Mergen markieren!")
            return
        result = self._show_merge_dialog(selected)
        if not result:
            return
        keep_item = result['keep_item']
        merge_items = result['merge_items']
        new_count = keep_item['Wieoft']
        new_last_used = keep_item['LastUsed']
        for item in merge_items:
            new_count += item['Wieoft']
            if item['LastUsed'] and (not new_last_used or item['LastUsed'] > new_last_used):
                new_last_used = item['LastUsed']
        if not messagebox.askyesno("Merge bestätigen", f"Soll '{keep_item['Titel']}' behalten werden?\nNeue Anzahl: {new_count}\nNeues Datum: {new_last_used}\n\nFolgende Items werden gelöscht:\n" + "\n".join([f"- {item['Titel']} (ID: {item['id']})" for item in merge_items])):
            return
        try:
            self.conn.autocommit = False
            update_sql = f"UPDATE {self.credentials['table']} SET Wieoft = %s, LastUsed = %s WHERE id = %s"
            self.cursor.execute(update_sql, (new_count, new_last_used, keep_item['id']))
            delete_ids = [item['id'] for item in merge_items]
            delete_sql = f"DELETE FROM {self.credentials['table']} WHERE id IN ({','.join(['%s']*len(delete_ids))})"
            self.cursor.execute(delete_sql, delete_ids)
            self.conn.commit()
            self.conn.autocommit = True
            self.selected_ids = set()
            self._refresh_data()
            self.status_label.config(text=f"Merge erfolgreich! {len(merge_items)} Items gelöscht, '{keep_item['Titel']}' aktualisiert")
            messagebox.showinfo("Erfolg", "Merge erfolgreich durchgeführt!")
        except mysql.connector.Error as e:
            self.conn.rollback()
            self.conn.autocommit = True
            messagebox.showerror("Fehler", f"Merge fehlgeschlagen: {e}")

    def _delete_items(self):
        selected = self._get_selected_items()
        if not selected:
            return
        if not messagebox.askyesno("Löschen bestätigen", f"Sollen folgende Items wirklich gelöscht werden?\n\n" + "\n".join([f"- {item['Titel']} (ID: {item['id']})" for item in selected])):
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
        selected = self._get_selected_items()
        if len(selected) != 1:
            messagebox.showwarning("Umbenennen", "Bitte genau ein Item zum Umbenennen markieren!")
            return
        item = selected[0]
        new_title = simpledialog.askstring("Umbenennen", f"Neuer Name für '{item['Titel']}':", parent=self.root, initialvalue=item['Titel'])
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
        self.root.mainloop()

    def __del__(self):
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
