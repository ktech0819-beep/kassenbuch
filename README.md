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

**ING-Kontoauszüge** werden gezielt unterstützt, auch wenn Datum und Betrag in
getrennten Zeilen stehen:

- Datumzeile (z. B. `05.01.2026` oder `05.01.`) gefolgt von Beschreibungszeilen
  und einer Betragzeile (z. B. `-1.234,56 S`)
- Kennzeichnungen `S` (Soll/Ausgabe) und `H` (Haben/Einnahme) am Betrag
- Jahreszahlen, die im Datum fehlen, werden aus der Zeitspanne des Auszugs
  abgeleitet (z. B. `Zeitraum: 01.01.2026 - 31.01.2026`)
- Stehen in einer Zeile **Betrag und Saldo** hintereinander (z. B.
  `15.01.2026 MIETE JANUAR -1.234,56 S 4.265,44 H`), wird der vorletzte Wert
  als Buchungsbetrag gewertet, der letzte (Saldo) ignoriert
- Textzeilen wie `Lastschrift`/`SEPA-LASTSCHRIFT` werden aus der Notiz gefiltert

## Datenspeicherung

Alle Daten liegen in `kassenbuch_daten.json` im selben Ordner – eine einfache, mitnehmbare Datei (Backup = Datei kopieren). Beschädigte oder fremde Datensätze werden beim Laden automatisch gefiltert.
