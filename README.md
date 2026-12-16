# Kassenbuch

Desktop-App (Tkinter) zur Erfassung monatlicher Einnahmen und Ausgaben mit Jahres- und Monatsübersicht. Reine Python-Standardbibliothek, keine Zusatzpakete.

## Starten

```bash
cd Kassenbuch
python kassenbuch.py        # bzw. python3
```

Falls tkinter fehlt (Linux): `sudo apt install python3-tk`

## Funktionen

- **Einträge erfassen**: Datum (TT.MM.JJJJ oder JJJJ-MM-TT), Art (Ausgabe/Einnahme), Kategorie, Betrag (deutsches Format: `1234,56` oder `1.234,56`), Notiz
- **Vordefinierte Kategorien**: Miete, Strom, Wasser, Internet/Handy, Versicherung, Lebensmittel, Mobilität, Streaming, Sonstiges – sowie Gehalt und Sonstige Einnahmen
- **Übersicht**: Tabelle aller Einträge mit Filter nach Jahr und Monat; Summen für Einnahmen, Ausgaben und Saldo
- **Diagramm-Tab**: Balkendiagramm mit Einnahmen (grün) und Ausgaben (rot) je Monat sowie dem Saldo (Delta) als blaue Linie; bei „Jahr: Alle" wird der Verlauf über alle Jahre angezeigt
- **Kategorie-Aufstellung**: Beträge je Kategorie für den gewählten Zeitraum
- **Löschen** einzelner Einträge (mit Rückfrage)
- **CSV-Export** (Excel-kompatibel, Semikolon-getrennt) der angezeigten Einträge
- **Import** von Kontoauszügen als CSV oder PDF/TXT:
  - CSV mit Spalten für Buchungstag/Datum und Betrag (Trenner `;` oder `,`)
  - PDF/Text mit Zeilen im Format `TT.MM.JJJJ Text   Betrag` (z. B. Kontoauszüge)
  - Vor dem Übernehmen erscheint eine **Vorschau**, in der Buchungen aussortiert werden können
  - Bereits vorhandene Buchungen werden als **Duplikate** erkannt und übersprungen
  - Kategorie wird auf „Sonstiges"/„Sonstige Einnahmen" gesetzt und lässt sich danach ändern

### Hinweise zum PDF-Import

PDF-Kontoauszüge sind nicht standardisiert. Der Import liest den Text der PDF
aus (eingebauter Extraktor, optional mit besserer Qualität via `pip install
pypdf`) und erkennt per Heuristik Zeilen mit Datum und Betrag. Saldo- und
Summenzeilen werden ignoriert. Prüfe die Vorschau vor dem Übernehmen – nicht
erkannte Buchungen lassen sich manuell nachtragen.

**ING-Kontoauszüge** werden gezielt unterstützt. Erkanntes Format: zwei
Datumzeilen, Beschreibungszeilen, dann eine Betragzeile mit **Saldo und
Buchungsbetrag** (in dieser Reihenfolge), jeweils mit `€`-Zeichen:

```
30.11.2026
30.11.2026
Hatzelmann
Lastschrift
ING-DIBA AG 5336773681 30.11.2026
-312,23 € -562,66 €
```

- Der **letzte Betrag** der Betragzeile ist der Buchungsbetrag, der erste ist
  der Saldo; gilt auch, wenn Betrag und Saldo ohne `€`-Zeichen auftreten
- Kennzeichnungen `S` (Soll) und `H` (Haben) am Betrag werden ausgewertet
- Jahreszahlen, die im Datum fehlen, werden aus der Zeitspanne des Auszugs
  abgeleitet (z. B. `Zeitraum: 01.01.2026 - 31.01.2026`)
- Rauschen (`ING-DIBA AG …`, `NR …`, Referenznummern mit `ARN…`/`Google Pay`,
  `Lastschrift`/`SEPA-…`) wird aus der Notiz gefiltert

## Datenspeicherung

Alle Daten liegen in `kassenbuch_daten.json` im selben Ordner – eine einfache, mitnehmbare Datei (Backup = Datei kopieren). Beschädigte oder fremde Datensätze werden beim Laden automatisch gefiltert.
