Nigs vergessen - eine einfache Einkaufsliste als single-php-Script

Der Datentransfer ist schlank, daß im Supermarkt auch eine Edge-Verbindung (mit ein bißchen Geduld) genügt (kann man in D leider viel zu oft testen....)

Dateien:
- index.php - die App (single php-Script)
- lischde.css - Stylesheet
- nv.js - JavaScript (wird nur vom lokalen Entwicklungsstand index_dev.php geladen; index_dev.php liegt nicht im Repo, siehe .gitignore)
- db_admin.py - Datenbank-Administration als Tkinter-GUI (s.u.)
- init.sql - legt Datenbank und leere Tabelle an (Erststart, siehe Voraussetzungen)
- .ht_cred.php - Zugangsdaten in den Variablen $dbserver, $user, $pw, $database, $table. Durch den Punkt am Dateinamen wird die Datei von einem xAMP-Server üblicherweise nicht ausgeliefert. Liegt NICHT im Git-Repo (.gitignore) und darf nie committet werden!

Voraussetzungen: ein xAMP-Server. Darauf legt man die Dateien in ein Verzeichnis, Zugriffsschutz auf das Verzeichnis über den xAMP-Server (siehe dort).

Auf einer MYSQL-Datenbank auf dem xAMP-Server muss die Tabelle angelegt sein (Name steht in .ht_cred.php, default 'standard'):

  CREATE TABLE standard (
    id INT AUTO_INCREMENT PRIMARY KEY,
    Titel VARCHAR(255) NOT NULL,
    Menge INT NOT NULL DEFAULT 1,    -- aktuell ungenutzt, wird immer 1
    Aktiv INT NOT NULL DEFAULT 1,    -- Bitmuster: 1=Daheim, 2=Ferienhaus, 3=beide, 0=gekauft/nirgends aktiv
    LastUsed DATE,                   -- Datum des letzten Einkaufs
    Wieoft INT NOT NULL DEFAULT 1,   -- wie oft gekauft (Top-Artikel + Schriftgröße)
    woimladen INT NULL               -- Position im Laden, die Liste wird danach sortiert
  );

Zum Anlegen genügt: `mysql -u root -p < init.sql` (legt die Datenbank `nigsverg` und die leere Tabelle `standard` an). DB-User und Grants werden separat vergeben (Beispiel als Kommentar in init.sql), die Zugangsdaten trägt man in .ht_cred.php ein.

Bedienung im Show-Modus (Aufruf ohne Parameter bzw. ?ebene=1):
- Ganz oben "Liste aktualisieren", quasi der Home-Button.
- Darunter "Artikel hinzufügen" sowie "Statistik nach Datum" / "Statistik nach Anzahl".
- Oben rechts in der Ecke der Link zur jeweils anderen Ebene ("zum Ferienhaus" bzw. "zum Daheim", siehe unten).

Im Show-Modus sieht man die aktiven Artikel der aktuellen Ebene, sortiert nach woimladen, dann Titel. Je häufiger ein Artikel gekauft wurde (Wieoft), desto größer die Schrift. Ein Click auf einen Artikel heißt "Gekauft": das Bit der aktuellen Ebene in Aktiv wird gelöscht und LastUsed aktualisiert.

Im Add-Modus (?hinzu=1) sieht man oben eine Anzahl Top-Artikel (Zahl in $anztop), darunter alle Artikel, die auf der aktuellen Ebene nicht aktiv sind, alphabetisch sortiert. Über das Textfeld filtert man die Liste live beim Tippen. Neue Artikel trägt man ein und clickt auf "Senden" (Aktiv wird auf das Bit der aktuellen Ebene gesetzt). Ein Click auf einen vorhandenen Artikel setzt das Bit - der Artikel taucht in der Liste auf.

In den Statistiken (?hinzu=2 bzw. ?hinzu=4) sieht man alle Artikel mit Wieoft und LastUsed. Ein Click auf einen Artikel fügt ihn wieder zur aktuellen Ebene hinzu.

Zwei Ebenen (Daheim / Ferienhaus):
Parameter ebene=1 (Daheim, Default) bzw. ebene=2 (Ferienhaus). Die Ebene ist als Bitmuster in der Spalte Aktiv abgelegt (1=Daheim, 2=Ferienhaus, 3=auf beiden Listen). Alle Links und das Formular führen ebene mit; der Link oben rechts wechselt zur anderen Ebene und behält dabei den aktuellen Modus bei. "Gekauft" löscht nur das Bit der aktuellen Ebene - ein Artikel mit Aktiv=3 bleibt nach dem Einkauf daheim also auf der Ferienhaus-Liste. Die Statistik ist global, Wieoft und LastUsed gelten pro Artikel, nicht pro Ebene.

db_admin.py:
Tkinter-GUI zur Pflege der Tabelle; liest die Zugangsdaten aus .ht_cred.php. Funktionen: Anzeigen, Subtext-Suche, Sortieren per Klick auf die Spaltenüberschrift, Umbenennen, Löschen, Merge mehrerer Einträge, Position (woimladen) setzen, Aktiv-Status 1-3 setzen (Bitmuster siehe oben), Doppelfilter. Der Hinweis zu MySQL 8.4 (mysql_native_password) steht im Docstring.

TODO:
- ein Konzept für die Menge (aktuell immer 1)
- Clear All für die Einkaufsliste (für die Merkriesen, die nicht einzeln abhaken müssen oder am Ende des Einkaufs "weg mit dem Rest")
- "Mist, verclickt" vulgo Undo-Funktion (zumindest der letzte Schritt, besser mehr)
