-- Účel: vytvoří tabulku osoby a naplní ji 15 smyšlenými příbuznými.
--       Slouží jako zkušební data pro agenta "Rodinný kalendář".
-- Jak funguje:
--   1. Smaže starou tabulku osoby, pokud existuje (skript jde spustit opakovaně).
--   2. Vytvoří tabulku osoby.
--   3. Vloží 15 osob. Prvních 10 má narozeniny po 3 dnech od 8. 12. do 4. 1.,
--      takže v každém okně "den + 7 dní" do konce roku 2026 slaví nejméně 2 lidé.
-- Historie verzí:
--   V0 – 2026-12-07 – First version

-- Smazání staré tabulky, aby šel skript spustit znovu.
DROP TABLE IF EXISTS osoby;

-- Tabulka příbuzných. Sloupec id chybí: osobu určuje jméno, příjmení a datum narození.
CREATE TABLE osoby (
    jmeno          VARCHAR(50)  NOT NULL,
    prijmeni       VARCHAR(50)  NOT NULL,
    datum_narozeni DATE         NOT NULL,
    vztah          VARCHAR(30)  NOT NULL,
    poznamka       VARCHAR(200),
    PRIMARY KEY (jmeno, prijmeni, datum_narozeni)
);

-- Deset osob s narozeninami po 3 dnech (prosinec a začátek ledna).
INSERT INTO osoby (jmeno, prijmeni, datum_narozeni, vztah, poznamka) VALUES
    ('Josef',   'Novák',     '1940-12-08', 'děda',    'luští křížovky'),
    ('Petr',    'Novák',     '1967-12-11', 'táta',    'sbírá vinylové desky'),
    ('Klára',   'Nováková',  '1999-12-14', 'sestra',  'běhá maratony'),
    ('Tereza',  'Černá',     '1965-12-17', 'teta',    'má ráda orchideje'),
    ('Milan',   'Veselý',    '1985-12-20', 'švagr',   'fanda do hokeje'),
    ('Eva',     'Nováková',  '1969-12-23', 'máma',    'ráda zahradničí'),
    ('Marie',   'Nováková',  '1943-12-26', 'babička', 'peče nejlepší buchty'),
    ('Vilém',   'Dvořák',    '1971-12-29', 'strýc',   'vášnivý rybář'),
    ('Ludmila', 'Dvořáková', '1945-01-01', 'babička', 'ráda hraje karty'),
    ('Jakub',   'Veselý',    '2020-01-04', 'synovec', 'miluje dinosaury');

-- Pět osob jinde v roce. Tomáš je narozený 29. února (zkouška přestupného roku).
INSERT INTO osoby (jmeno, prijmeni, datum_narozeni, vztah, poznamka) VALUES
    ('Tomáš',    'Novák',     '1996-02-29', 'bratr',      'hraje na kytaru'),
    ('Barbora',  'Dvořáková', '1992-05-17', 'sestřenice', 'cestuje po Asii'),
    ('Ondřej',   'Černý',     '2001-06-08', 'bratranec',  'studuje informatiku'),
    ('Veronika', 'Černá',     '1994-08-03', 'sestřenice', 'pracuje jako veterinářka'),
    ('Vojtěch',  'Dvořák',    '2005-10-21', 'bratranec',  'hraje fotbal');
