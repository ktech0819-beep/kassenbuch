#!/usr/bin/env python3
"""Kassenbuch – Desktop-App zur Erfassung von Einnahmen und Ausgaben.

Start:
    python kassenbuch.py

Die Daten werden als JSON-Datei (kassenbuch_daten.json) neben diesem
Skript gespeichert. Keine externen Abhängigkeiten, nur Python-Standardbibliothek.
"""

import csv
import datetime
import json
import os
import re
import sys
import uuid

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    TK_AVAILABLE = True
except ImportError:
    TK_AVAILABLE = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "kassenbuch_daten.json")

CATEGORIES = {
    "Ausgabe": [
        "Miete",
        "Strom",
        "Wasser",
        "Internet / Handy",
        "Versicherung",
        "Lebensmittel",
        "Mobilität",
        "Streaming",
        "Sonstiges",
    ],
    "Einnahme": [
        "Gehalt",
        "Sonstige Einnahmen",
    ],
}

MONTH_NAMES = [
    "Januar", "Februar", "März", "April", "Mai", "Juni",
    "Juli", "August", "September", "Oktober", "November", "Dezember",
]


def parse_amount(text):
    value = str(text).strip()
    if not value:
        return None
    if "," in value:
        normalized = value.replace(".", "").replace(",", ".")
    elif value.count(".") > 1:
        normalized = value.replace(".", "")
    else:
        head, _, tail = value.partition(".")
        if len(tail) > 2:
            normalized = head + tail
        else:
            normalized = value
    try:
        amount = float(normalized)
    except ValueError:
        return None
    if amount <= 0 or amount >= 1e12:
        return None
    return int(round(amount * 100))


def cents_to_str(cents):
    return ("%.2f" % (cents / 100)).replace(".", ",")


def cents_to_euro(cents):
    sign = "-" if cents < 0 else ""
    return sign + cents_to_str(abs(cents)) + " €"


def normalize_date(text):
    value = str(text).strip()
    for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def validate_entry(date, kind, category, amount_text, note):
    iso_date = normalize_date(date)
    if not iso_date:
        raise ValueError("Bitte ein gültiges Datum eingeben (TT.MM.JJJJ oder JJJJ-MM-TT).")
    if kind not in CATEGORIES:
        raise ValueError("Ungültige Art.")
    if category not in CATEGORIES[kind]:
        raise ValueError("Bitte eine gültige Kategorie wählen.")
    cents = parse_amount(amount_text)
    if cents is None:
        raise ValueError("Bitte einen gültigen Betrag größer 0 eingeben.")
    return {
        "id": uuid.uuid4().hex,
        "date": iso_date,
        "kind": kind,
        "category": category,
        "cents": cents,
        "note": str(note).strip(),
    }


def load_entries(path=DATA_FILE):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    valid = []
    known_kinds = set(CATEGORIES)
    for item in data:
        if not isinstance(item, dict):
            continue
        if item.get("kind") not in known_kinds:
            continue
        if item.get("category") not in CATEGORIES.get(item.get("kind"), []):
            continue
        if not isinstance(item.get("date"), str) or not normalize_date(item["date"]):
            continue
        cents = item.get("cents")
        if not isinstance(cents, int) or cents <= 0:
            continue
        valid.append({
            "id": str(item.get("id") or uuid.uuid4().hex),
            "date": normalize_date(item["date"]),
            "kind": item["kind"],
            "category": item["category"],
            "cents": cents,
            "note": str(item.get("note") or ""),
        })
    return valid


def save_entries(entries, path=DATA_FILE):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def filter_entries(entries, year=None, month=None):
    result = []
    for entry in entries:
        if year is not None and int(entry["date"][:4]) != year:
            continue
        if month is not None and int(entry["date"][5:7]) != month:
            continue
        result.append(entry)
    return sorted(result, key=lambda e: (e["date"], e["id"]), reverse=True)


def totals(entries):
    income = sum(e["cents"] for e in entries if e["kind"] == "Einnahme")
    expense = sum(e["cents"] for e in entries if e["kind"] == "Ausgabe")
    return {"income": income, "expense": expense, "balance": income - expense}


def category_totals(entries, kind):
    result = {}
    for entry in entries:
        if entry["kind"] != kind:
            continue
        result[entry["category"]] = result.get(entry["category"], 0) + entry["cents"]
    return result


def time_series(entries, year=None):
    if year is not None:
        labels = list(MONTH_NAMES)
        income = [0] * 12
        expense = [0] * 12
        for entry in filter_entries(entries, year, None):
            index = int(entry["date"][5:7]) - 1
            if entry["kind"] == "Einnahme":
                income[index] += entry["cents"]
            else:
                expense[index] += entry["cents"]
        return labels, income, expense
    years = sorted({int(entry["date"][:4]) for entry in entries})
    labels = [str(y) for y in years]
    income = [0] * len(years)
    expense = [0] * len(years)
    index_of = {y: i for i, y in enumerate(years)}
    for entry in entries:
        index = index_of[int(entry["date"][:4])]
        if entry["kind"] == "Einnahme":
            income[index] += entry["cents"]
        else:
            expense[index] += entry["cents"]
    return labels, income, expense


def nice_ceiling(value_cents):
    if value_cents <= 0:
        return 1
    exponent = max(0, len(str(value_cents)) - 1)
    for factor in (1, 2, 5, 10):
        limit = factor * (10 ** exponent)
        if value_cents <= limit:
            return limit
    return 10 ** (exponent + 1)


def export_csv(entries, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Datum", "Art", "Kategorie", "Betrag EUR", "Notiz"])
        for entry in sorted(entries, key=lambda e: e["date"]):
            writer.writerow([
                datetime.date.fromisoformat(entry["date"]).strftime("%d.%m.%Y"),
                entry["kind"],
                entry["category"],
                cents_to_str(entry["cents"]),
                entry["note"],
            ])


DATE_LINE_RE = re.compile(r"\b(\d{1,2}\.\d{1,2}\.\d{2,4})\b")
AMOUNT_LINE_RE = re.compile(
    r"(-?)\s*((?:\d{1,3}(?:\.\d{3})+|\d+),\d{2})\s*([SH])?(?:\s*(?:€|EUR))?")
DATE_ONLY_RE = re.compile(
    r"^(\d{1,2}\.\d{1,2}\.(\d{4}|\d{2})?)"
    r"(\s+\d{1,2}\.\d{1,2}\.(\d{4}|\d{2})?)?$")
DATE_TOKEN_RE = re.compile(r"\b(\d{1,2}\.\d{1,2}\.(\d{4}|\d{2})?)\b")
SKIP_LINE_WORDS = (
    "saldo", "summe", "kontostand", "übertrag", "uebertrag", "zwischensumme",
    "kontoauszug", "zeitraum", "seite", "buchungstag", "wertstellung",
    "kontonummer", "kundennummer", "kundennr", "iban", "blz",
)
GENERIC_NOTE_LINES = {
    "lastschrift", "gutschrift", "überweisung", "ueberweisung", "abbuchung",
    "sepa-lastschrift", "sepa-gutschrift", "sepa-überweisung",
    "sepa-ueberweisung", "kartenzahlung", "sonstige",
}


def _full_date(token, default_year):
    parts = token.split(".")
    if len(parts) < 2:
        return None
    year_part = parts[2] if len(parts) >= 3 and parts[2] else str(default_year)
    if len(year_part) == 2:
        year_part = "20" + year_part
    return normalize_date("%s.%s.%s" % (parts[0], parts[1], year_part))


def _statement_year(text):
    match = re.search(r"zeitraum[^\n]{0,60}?(\d{1,2}\.\d{1,2}\.(\d{4}))", text, re.I)
    if match:
        return int(match.group(2))
    match = re.search(r"kontoauszug[^\n]{0,40}?(\d{1,3})/(\d{4})", text, re.I)
    if match:
        return int(match.group(2))
    for token in DATE_TOKEN_RE.finditer(text):
        iso = _full_date(token.group(1), None)
        if iso:
            return int(iso[:4])
    return datetime.date.today().year


def _sign_from(match, suffix_group):
    negative = bool(match.group(1)) or bool(match.group(3))
    suffix = (match.group(suffix_group) or "").upper()
    if suffix == "S":
        negative = True
    elif suffix == "H":
        negative = False
    return negative


def parse_bank_amount(text):
    value = str(text).strip().replace(" ", "").replace("\xa0", "").replace("'", "")
    negative = False
    if value.endswith("-"):
        negative = True
        value = value[:-1]
    if value.startswith("-"):
        negative = True
        value = value[1:]
    elif value.startswith("+"):
        value = value[1:]
    cents = parse_amount(value)
    if cents is None:
        return None
    return -cents if negative else cents


def parse_csv_text(text):
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        return []
    sample = lines[0]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    rows = list(csv.reader(lines, delimiter=delimiter))
    header = [cell.strip().strip('"').lower() for cell in rows[0]]

    def find_col(names):
        for index, head in enumerate(header):
            if any(name in head for name in names):
                return index
        return None

    date_i = find_col(("buchungstag", "buchungsdatum", "datum", "valuta", "date"))
    amount_i = find_col(("betrag", "umsatz", "wert", "amount"))
    note_i = find_col(("verwendung", "buchungstext", "beschreibung", "text", "notiz"))
    if date_i is None or amount_i is None:
        return []

    parsed = []
    for row in rows[1:]:
        if len(row) <= max(date_i, amount_i):
            continue
        iso = normalize_date(row[date_i])
        cents = parse_bank_amount(row[amount_i])
        if not iso or cents is None:
            continue
        note = ""
        if note_i is not None and note_i < len(row):
            note = row[note_i].strip()[:120]
        parsed.append({"date": iso, "cents": cents, "note": note})
    return parsed


def _is_noise_note(lowered):
    if lowered in GENERIC_NOTE_LINES or lowered.startswith("sepa-"):
        return True
    if "ing-diba" in lowered or "diba ag" in lowered:
        return True
    if lowered.startswith("nr "):
        return True
    if "google pay" in lowered or re.search(r"arn\d{6,}", lowered):
        return True
    if re.fullmatch(r"[\d.\s]{10,}", lowered):
        return True
    return False


def _normalize_statement_text(text):
    replacements = {
        "\u2212": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u00a0": " ",
        "\u202f": " ",
        "\u2009": " ",
        "\u2007": " ",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def _amounts_only_line(line, amount_matches):
    if not amount_matches:
        return False
    if DATE_LINE_RE.search(line):
        return False
    rest = AMOUNT_LINE_RE.sub(" ", line)
    rest = re.sub(r"(?i)\b[hs]\b", " ", rest)
    rest = rest.replace("€", " ").replace("EUR", " ").replace("EUR", " ")
    return not re.search(r"[A-Za-zÄÖÜäöüß]", rest)


def parse_bank_lines(text):
    text = _normalize_statement_text(text)
    year = _statement_year(text)
    parsed = []
    pending = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        lowered = line.lower()
        if any(word in lowered for word in SKIP_LINE_WORDS):
            continue

        amount_matches = list(AMOUNT_LINE_RE.finditer(line))
        amounts_only = _amounts_only_line(line, amount_matches)
        if amounts_only:
            if pending is None:
                continue
            match = amount_matches[-1]
            cents = parse_amount(match.group(2))
            if cents is None:
                continue
            if _sign_from(match, 3):
                cents = -cents
            parsed.append({
                "date": pending["date"],
                "cents": cents,
                "note": " ".join(pending["notes"])[:120],
            })
            pending = None
            continue

        date_only = DATE_ONLY_RE.fullmatch(line)
        if date_only:
            iso = _full_date(date_only.group(1), year)
            if iso:
                pending = {"date": iso, "notes": []}
            continue

        date_match = DATE_LINE_RE.search(line)
        if date_match and amount_matches:
            iso = _full_date(date_match.group(1), year)
            match = amount_matches[-1]
            cents = parse_amount(match.group(2))
            if iso and cents is not None:
                if _sign_from(match, 3):
                    cents = -cents
                note = line[:match.start()] + " " + line[match.end():]
                note = DATE_LINE_RE.sub(" ", note)
                note = re.sub(r"[-+]?\d[\d.,]*,?\d{0,2}", " ", note)
                note = note.replace("€", " ").replace("EUR", " ")
                note = re.sub(r"(?i)\b[hs]\b", " ", note)
                note = re.sub(r"\s{2,}", " ", note).strip(" -;.,")
                parsed.append({"date": iso, "cents": cents, "note": note[:120]})
                continue

        if date_match:
            iso = _full_date(date_match.group(1), year)
            if iso:
                if pending is None or (pending["date"] != iso and not pending["notes"]):
                    pending = {"date": iso, "notes": []}
                    rest = line[date_match.end():].strip()
                    if rest and not _is_noise_note(lowered):
                        pending["notes"].append(rest)
                elif not _is_noise_note(lowered):
                    pending["notes"].append(line)
                continue

        if pending is not None:
            if not _is_noise_note(lowered):
                pending["notes"].append(line)

    return parsed


def merge_new_entries(existing, parsed):
    known = {(e["date"], abs(e["cents"]), e["note"]) for e in existing}
    added = []
    skipped = 0
    for item in parsed:
        key = (item["date"], abs(item["cents"]), item["note"])
        if key in known:
            skipped += 1
            continue
        known.add(key)
        income = item["cents"] > 0
        added.append({
            "id": uuid.uuid4().hex,
            "date": item["date"],
            "kind": "Einnahme" if income else "Ausgabe",
            "category": "Sonstige Einnahmen" if income else "Sonstiges",
            "cents": abs(item["cents"]),
            "note": item["note"],
        })
    return added, skipped


def parse_import_file(path):
    extension = os.path.splitext(path)[1].lower()
    if extension == ".pdf":
        text = extract_pdf_text(path)
    else:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
            text = f.read()
    if extension == ".csv":
        return parse_csv_text(text)
    return parse_bank_lines(text)


def extract_pdf_text(path):
    for module_name in ("pypdf", "PyPDF2"):
        try:
            module = __import__(module_name, fromlist=["PdfReader"])
            reader = module.PdfReader(path)
            return "\n".join((page.extract_text() or "") for page in reader.pages)
        except ImportError:
            continue
        except Exception:
            continue
    try:
        import shutil
        import subprocess
        if shutil.which("pdftotext"):
            result = subprocess.run(
                ["pdftotext", "-layout", path, "-"],
                capture_output=True, check=True)
            return result.stdout.decode("utf-8", "replace")
    except Exception:
        pass
    return _extract_pdf_text_builtin(path)


def _extract_pdf_text_builtin(path):
    import zlib
    with open(path, "rb") as f:
        data = f.read()
    chunks = []
    for stream_match in re.finditer(
            rb"stream(?:\r\n|\n|\r)(.*?)endstream", data, re.S):
        raw = stream_match.group(1)
        try:
            raw = zlib.decompress(raw)
        except Exception:
            pass
        if b"(" not in raw:
            continue
        lines = []
        for op_match in re.finditer(
                rb"\((?:\\.|[^\\()])*\)\s*Tj|\[.*?\]\s*TJ", raw, re.S):
            parts = []
            for string_match in re.finditer(rb"\((?:\\.|[^\\()])*\)", op_match.group(0)):
                part = string_match.group(0)[1:-1]
                part = re.sub(rb"\\([()\\])", rb"\1", part)
                part = re.sub(
                    rb"\\([0-7]{1,3})",
                    lambda octal: bytes([int(octal.group(1), 8) & 0xFF]),
                    part)
                parts.append(part)
            if parts:
                lines.append(b" ".join(parts).decode("latin-1", "replace"))
        if lines:
            chunks.append("\n".join(lines))
    return "\n".join(chunks)


if TK_AVAILABLE:

    class KassenbuchApp:
        def __init__(self, root):
            self.root = root
            self.root.title("Kassenbuch")
            self.root.geometry("980x640")
            self.entries = load_entries()
            self._build_ui()
            self._refresh()

        def _build_ui(self):
            self.notebook = ttk.Notebook(self.root)
            self.notebook.pack(fill="both", expand=True)
            tab_data = ttk.Frame(self.notebook)
            tab_chart = ttk.Frame(self.notebook)
            self.notebook.add(tab_data, text="Buchungen")
            self.notebook.add(tab_chart, text="Diagramm")
            self.notebook.bind("<<NotebookTabChanged>>", lambda e: self._draw_chart())

            self.chart_canvas = tk.Canvas(tab_chart, bg="white", highlightthickness=0)
            self.chart_canvas.pack(fill="both", expand=True)
            self.chart_canvas.bind("<Configure>", lambda e: self._draw_chart())

            filter_frame = ttk.Frame(tab_data, padding=(10, 10, 10, 0))
            filter_frame.pack(fill="x")
            ttk.Label(filter_frame, text="Jahr:").pack(side="left")
            self.year_var = tk.StringVar(value="Alle")
            self.year_box = ttk.Combobox(filter_frame, textvariable=self.year_var,
                                         width=8, state="readonly")
            self.year_box.pack(side="left", padx=(4, 16))
            ttk.Label(filter_frame, text="Monat:").pack(side="left")
            self.month_var = tk.StringVar(value="Alle")
            self.month_box = ttk.Combobox(filter_frame, textvariable=self.month_var,
                                          width=12, state="readonly",
                                          values=["Alle"] + MONTH_NAMES)
            self.month_box.pack(side="left", padx=4)
            self.year_box.bind("<<ComboboxSelected>>", lambda e: self._refresh())
            self.month_box.bind("<<ComboboxSelected>>", lambda e: self._refresh())

            self.summary_var = tk.StringVar(value="")
            ttk.Label(self.root, textvariable=self.summary_var, padding=(12, 8),
                      font=("", 11, "bold")).pack(fill="x")

            main_pane = ttk.PanedWindow(tab_data, orient="horizontal")
            main_pane.pack(fill="both", expand=True, padx=10, pady=(0, 10))

            left = ttk.Frame(main_pane)
            right = ttk.Frame(main_pane)
            main_pane.add(left, weight=3)
            main_pane.add(right, weight=2)

            columns = ("datum", "art", "kategorie", "betrag", "notiz")
            self.tree = ttk.Treeview(left, columns=columns, show="headings")
            headers = [("datum", "Datum", 90), ("art", "Art", 80),
                       ("kategorie", "Kategorie", 140), ("betrag", "Betrag", 100),
                       ("notiz", "Notiz", 220)]
            for key, label, width in headers:
                self.tree.heading(key, text=label)
                self.tree.column(key, width=width, anchor="w")
            tree_scroll = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
            self.tree.configure(yscrollcommand=tree_scroll.set)
            self.tree.pack(side="left", fill="both", expand=True)
            tree_scroll.pack(side="right", fill="y")
            self.tree.tag_configure("einnahme", foreground="#166534")
            self.tree.tag_configure("ausgabe", foreground="#991b1b")

            cat_columns = ("kategorie", "betrag")
            self.cat_tree = ttk.Treeview(right, columns=cat_columns, show="headings")
            self.cat_tree.heading("kategorie", text="Kategorie")
            self.cat_tree.heading("betrag", text="Betrag")
            self.cat_tree.column("kategorie", width=150, anchor="w")
            self.cat_tree.column("betrag", width=110, anchor="e")
            cat_scroll = ttk.Scrollbar(right, orient="vertical", command=self.cat_tree.yview)
            self.cat_tree.configure(yscrollcommand=cat_scroll.set)
            self.cat_tree.pack(side="left", fill="both", expand=True)
            cat_scroll.pack(side="right", fill="y")

            form = ttk.LabelFrame(tab_data, text=" Neuer Eintrag ", padding=10)
            form.pack(fill="x", padx=10, pady=(0, 10))

            ttk.Label(form, text="Datum:").grid(row=0, column=0, sticky="w")
            self.date_var = tk.StringVar(
                value=datetime.date.today().strftime("%d.%m.%Y"))
            ttk.Entry(form, textvariable=self.date_var, width=12).grid(row=1, column=0, padx=(0, 10))

            ttk.Label(form, text="Art:").grid(row=0, column=1, sticky="w")
            self.kind_var = tk.StringVar(value="Ausgabe")
            kind_box = ttk.Combobox(form, textvariable=self.kind_var, width=10,
                                    state="readonly", values=list(CATEGORIES))
            kind_box.grid(row=1, column=1, padx=(0, 10))
            kind_box.bind("<<ComboboxSelected>>", lambda e: self._update_categories())

            ttk.Label(form, text="Kategorie:").grid(row=0, column=2, sticky="w")
            self.category_var = tk.StringVar(value=CATEGORIES["Ausgabe"][0])
            self.category_box = ttk.Combobox(form, textvariable=self.category_var,
                                             width=16, state="readonly")
            self.category_box.grid(row=1, column=2, padx=(0, 10))

            ttk.Label(form, text="Betrag (€):").grid(row=0, column=3, sticky="w")
            self.amount_var = tk.StringVar()
            ttk.Entry(form, textvariable=self.amount_var, width=12).grid(row=1, column=3, padx=(0, 10))

            ttk.Label(form, text="Notiz:").grid(row=0, column=4, sticky="w")
            self.note_var = tk.StringVar()
            ttk.Entry(form, textvariable=self.note_var, width=30).grid(row=1, column=4, padx=(0, 10))

            ttk.Button(form, text="Hinzufügen", command=self.on_add).grid(row=1, column=5)
            form.columnconfigure(4, weight=1)

            actions = ttk.Frame(tab_data, padding=(10, 0, 10, 10))
            actions.pack(fill="x")
            ttk.Button(actions, text="Ausgewählten Eintrag löschen",
                       command=self.on_delete).pack(side="left")
            ttk.Button(actions, text="CSV-Export (Excel)",
                       command=self.on_export).pack(side="left", padx=8)
            ttk.Button(actions, text="Importieren (CSV/PDF)",
                       command=self.on_import).pack(side="left")

            self.status_var = tk.StringVar(value="")
            ttk.Label(self.root, textvariable=self.status_var, padding=(12, 2),
                      foreground="#555555").pack(fill="x")

        def _draw_chart(self):
            canvas = self.chart_canvas
            canvas.delete("all")
            width = canvas.winfo_width()
            height = canvas.winfo_height()
            if width < 80 or height < 80:
                return

            year, _month = self._current_filter()
            labels, income, expense = time_series(self.entries, year)
            if not labels or not any(income) and not any(expense):
                canvas.create_text(width / 2, height / 2,
                                   text="Keine Daten im gewählten Zeitraum",
                                   fill="#888888", font=("", 13))
                return

            balance = [i - e for i, e in zip(income, expense)]
            pad_left, pad_right, pad_top, pad_bottom = 70, 20, 46, 40
            plot_w = width - pad_left - pad_right
            plot_h = height - pad_top - pad_bottom

            max_val = nice_ceiling(max(max(income, default=0), max(expense, default=0), 1))
            min_val = min(min(balance, default=0), 0)
            if min_val < 0:
                min_val = -nice_ceiling(-min_val)
            span = max_val - min_val

            def y_of(value):
                return pad_top + plot_h * (1 - (value - min_val) / span)

            zero_y = y_of(0)
            canvas.create_line(pad_left, zero_y, width - pad_right, zero_y,
                               fill="#c3c9d4", width=1)
            gridlines = 5
            for i in range(gridlines + 1):
                value = min_val + span * i / gridlines
                y = y_of(value)
                canvas.create_line(pad_left, y, width - pad_right, y,
                                   fill="#eef1f6", width=1)
                canvas.create_text(6, y, anchor="w", fill="#6b7280",
                                   text=cents_to_euro(int(value)), font=("", 8))

            n = len(labels)
            group_w = plot_w / n
            bar_w = group_w * 0.3
            line_points = []
            for i in range(n):
                center = pad_left + group_w * (i + 0.5)
                income_h = (y_of(income[i]), y_of(0)) if income[i] else None
                if income[i]:
                    y1, y0 = income_h
                    canvas.create_rectangle(center - bar_w - 2, y1, center - 2, y0,
                                            fill="#16a34a", outline="")
                if expense[i]:
                    canvas.create_rectangle(center + 2, y_of(expense[i]), center + bar_w + 2, y_of(0),
                                            fill="#dc2626", outline="")
                line_points.append((center, y_of(balance[i])))
                canvas.create_text(center, height - 22, fill="#6b7280",
                                   text=labels[i], font=("", 8))

            if len(line_points) > 1:
                canvas.create_line(line_points, fill="#2563eb", width=2, smooth=True)
            for x, y in line_points:
                canvas.create_oval(x - 3, y - 3, x + 3, y + 3,
                                   fill="#2563eb", outline="")

            title = "Jahresverlauf %d" % year if year is not None else "Verlauf über alle Jahre"
            canvas.create_text(pad_left, 16, anchor="w", fill="#1e2430",
                               text=title, font=("", 11, "bold"))

            legend_x = pad_left
            legend_y = 32
            for color, label in (("#16a34a", "Einnahmen"), ("#dc2626", "Ausgaben"),
                                 ("#2563eb", "Saldo (Delta)")):
                canvas.create_rectangle(legend_x, legend_y, legend_x + 12, legend_y + 12,
                                        fill=color, outline="")
                canvas.create_text(legend_x + 18, legend_y + 6, anchor="w",
                                   fill="#333333", text=label, font=("", 9))
                legend_x += 130

        def _current_filter(self):
            year = self.year_var.get()
            month = self.month_var.get()
            return (None if year == "Alle" else int(year),
                    None if month == "Alle" else MONTH_NAMES.index(month) + 1)

        def _update_categories(self):
            kind = self.kind_var.get()
            self.category_box["values"] = CATEGORIES[kind]
            self.category_var.set(CATEGORIES[kind][0])

        def _visible(self):
            year, month = self._current_filter()
            return filter_entries(self.entries, year, month)

        def _refresh(self):
            years = sorted({int(e["date"][:4]) for e in self.entries})
            current = self.year_var.get()
            if current != "Alle" and int(current) not in years:
                self.year_var.set("Alle")
            self.year_box["values"] = ["Alle"] + [str(y) for y in years]

            visible = self._visible()
            self.tree.delete(*self.tree.get_children())
            for entry in visible:
                tag = "einnahme" if entry["kind"] == "Einnahme" else "ausgabe"
                self.tree.insert("", "end", iid=entry["id"], tags=(tag,), values=(
                    datetime.date.fromisoformat(entry["date"]).strftime("%d.%m.%Y"),
                    entry["kind"],
                    entry["category"],
                    cents_to_euro(entry["cents"]),
                    entry["note"],
                ))

            sum_total = totals(visible)
            self.summary_var.set(
                "Einnahmen: %s    Ausgaben: %s    Saldo: %s    (%d Einträge)"
                % (cents_to_euro(sum_total["income"]),
                   cents_to_euro(sum_total["expense"]),
                   cents_to_euro(sum_total["balance"]),
                   len(visible)))

            self.cat_tree.delete(*self.cat_tree.get_children())
            for kind in ("Einnahme", "Ausgabe"):
                cat_sum = category_totals(visible, kind)
                if not cat_sum:
                    continue
                self.cat_tree.insert("", "end", open=True,
                                     text="", values=("— %s —" % kind, ""))
                for category in CATEGORIES[kind]:
                    if category in cat_sum:
                        self.cat_tree.insert("", "end", values=(
                            category, cents_to_euro(cat_sum[category])))
            self._draw_chart()

        def on_add(self):
            try:
                entry = validate_entry(self.date_var.get(), self.kind_var.get(),
                                       self.category_var.get(), self.amount_var.get(),
                                       self.note_var.get())
            except ValueError as exc:
                messagebox.showerror("Ungültige Eingabe", str(exc))
                return
            self.entries.append(entry)
            save_entries(self.entries)
            self.amount_var.set("")
            self.note_var.set("")
            self._sync_year_filter(entry["date"])
            self._refresh()
            self.status_var.set("Eintrag gespeichert: %s %s" % (
                entry["category"], cents_to_euro(entry["cents"])))

        def _sync_year_filter(self, iso_date):
            year = str(int(iso_date[:4]))
            if self.year_var.get() == "Alle":
                return
            self.year_var.set(year)
            self.month_var.set(MONTH_NAMES[int(iso_date[5:7]) - 1])

        def on_delete(self):
            selected = self.tree.selection()
            if not selected:
                self.status_var.set("Kein Eintrag ausgewählt.")
                return
            if not messagebox.askyesno("Löschen",
                                       "Ausgewählten Eintrag wirklich löschen?"):
                return
            ids = set(selected)
            self.entries = [e for e in self.entries if e["id"] not in ids]
            save_entries(self.entries)
            self._refresh()
            self.status_var.set("%d Eintrag/Einträge gelöscht." % len(ids))

        def on_export(self):
            path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV (Excel)", "*.csv")],
                initialfile="kassenbuch_export.csv")
            if not path:
                return
            export_csv(self._visible(), path)
            self.status_var.set("Exportiert: %s" % path)

        def on_import(self):
            path = filedialog.askopenfilename(
                filetypes=[
                    ("Kontoauszug / Buchungen", "*.csv;*.pdf;*.txt"),
                    ("CSV", "*.csv"),
                    ("PDF", "*.pdf"),
                    ("Text", "*.txt"),
                ])
            if not path:
                return
            try:
                parsed = parse_import_file(path)
            except Exception as exc:
                messagebox.showerror(
                    "Import fehlgeschlagen",
                    "Die Datei konnte nicht gelesen werden:\n%s" % exc)
                return
            if not parsed:
                messagebox.showinfo(
                    "Import",
                    "Keine Buchungen erkannt.\n\n"
                    "Unterstützt werden CSV-Dateien mit Spalten für Datum und "
                    "Betrag sowie PDF-/Text-Kontoauszüge mit Zeilen im Format "
                    "'Datum ... Betrag'.")
                return
            self._show_import_preview(path, parsed)

        def _show_import_preview(self, path, parsed):
            preview = tk.Toplevel(self.root)
            preview.title("Import-Vorschau (%d Buchungen)" % len(parsed))
            preview.geometry("720x480")
            preview.transient(self.root)

            ttk.Label(preview, text=os.path.basename(path), padding=(10, 8)).pack(fill="x")
            ttk.Label(
                preview,
                text="Kategorie wird auf 'Sonstiges' gesetzt und kann danach "
                     "im Hauptfenster geändert werden. Markierte Zeilen "
                     "ausschließen, dann 'Übernehmen'.",
                wraplength=680, padding=(10, 0)).pack(fill="x")

            columns = ("datum", "betrag", "notiz")
            tree = ttk.Treeview(preview, columns=columns, show="headings",
                                selectmode="extended")
            for key, label, width, anchor in (
                    ("datum", "Datum", 100, "w"),
                    ("betrag", "Betrag", 110, "e"),
                    ("notiz", "Notiz", 440, "w")):
                tree.heading(key, text=label)
                tree.column(key, width=width, anchor=anchor)
            scroll = ttk.Scrollbar(preview, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scroll.set)
            tree.pack(fill="both", expand=True, padx=10, pady=(8, 4))
            scroll.place(relx=1.0, rely=0.12, relheight=0.75, anchor="ne")

            row_ids = {}
            for item in parsed:
                iid = tree.insert("", "end", values=(
                    datetime.date.fromisoformat(item["date"]).strftime("%d.%m.%Y"),
                    cents_to_euro(item["cents"]),
                    item["note"],
                ))
                row_ids[iid] = item
            tree.tag_configure("negativ", foreground="#991b1b")

            button_bar = ttk.Frame(preview, padding=10)
            button_bar.pack(fill="x")

            def remove_selected():
                for iid in tree.selection():
                    row_ids.pop(iid, None)
                    tree.delete(iid)

            def apply_import():
                chosen = list(row_ids.values())
                preview.destroy()
                added, skipped = merge_new_entries(self.entries, chosen)
                if added:
                    self.entries.extend(added)
                    save_entries(self.entries)
                    self._refresh()
                self.status_var.set(
                    "Import: %d übernommen, %d Duplikate übersprungen "
                    "(aus %s)" % (len(added), skipped, os.path.basename(path)))

            ttk.Button(button_bar, text="Markierte entfernen",
                       command=remove_selected).pack(side="left")
            ttk.Button(button_bar, text="Übernehmen",
                       command=apply_import).pack(side="right")
            ttk.Button(button_bar, text="Abbrechen",
                       command=preview.destroy).pack(side="right", padx=8)


def debug_import(path):
    text = extract_pdf_text(path) if path.lower().endswith(".pdf") else open(
        path, "r", encoding="utf-8-sig", errors="replace").read()
    print("=== Extrahierter Text ===")
    print(text)
    print("=== Erkannte Buchungen ===")
    for entry in parse_bank_lines(text):
        print("%s  %s  %s" % (entry["date"], cents_to_euro(entry["cents"]), entry["note"]))
    return 0


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--debug-import":
        return debug_import(sys.argv[2])
    if not TK_AVAILABLE:
        print("tkinter ist nicht verfügbar. Bitte Python mit tkinter installieren,")
        print("z. B. mit: sudo apt install python3-tk")
        return 1
    root = tk.Tk()
    KassenbuchApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
