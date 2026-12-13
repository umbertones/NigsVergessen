-- init.sql - leere Datenbank fuer "Nigs vergessen" (Erststart)
-- Aufruf als DB-Admin, z.B.:
--   mysql -u root -p < init.sql
--
-- DB-User und Rechte bitte separat vergeben und NICHT committen, z.B.:
--   CREATE USER 'nigsvg'@'localhost' IDENTIFIED BY '<passwort>';
--   GRANT ALL PRIVILEGES ON nigsverg.* TO 'nigsvg'@'localhost';
--   FLUSH PRIVILEGES;
-- Die Zugangsdaten traegt man in .ht_cred.php ein ($dbserver, $user, $pw, $database, $table).

CREATE DATABASE IF NOT EXISTS nigsverg CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE nigsverg;

CREATE TABLE IF NOT EXISTS standard (
  id INT AUTO_INCREMENT PRIMARY KEY,
  Titel VARCHAR(255) NOT NULL,
  Menge INT NOT NULL DEFAULT 1,    -- aktuell ungenutzt, wird immer 1
  Aktiv INT NOT NULL DEFAULT 1,    -- Bitmuster: 1=Daheim, 2=Ferienhaus, 3=beide, 0=gekauft/nirgends aktiv
  LastUsed DATE,                   -- Datum des letzten Einkaufs
  Wieoft INT NOT NULL DEFAULT 1,   -- wie oft gekauft (Top-Artikel + Schriftgroesse)
  woimladen INT NULL               -- Position im Laden, die Liste wird danach sortiert
);
