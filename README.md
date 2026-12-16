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
- **Kategorie-Aufstellung**: Beträge je Kategorie für den gewählten Zeitraum
- **Löschen** einzelner Einträge (mit Rückfrage)
- **CSV-Export** (Excel-kompatibel, Semikolon-getrennt) der angezeigten Einträge

## Datenspeicherung

Alle Daten liegen in `kassenbuch_daten.json` im selben Ordner – eine einfache, mitnehmbare Datei (Backup = Datei kopieren). Beschädigte oder fremde Datensätze werden beim Laden automatisch gefiltert.
