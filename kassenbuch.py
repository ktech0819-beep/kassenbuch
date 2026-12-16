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
            filter_frame = ttk.Frame(self.root, padding=(10, 10, 10, 0))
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

            main_pane = ttk.PanedWindow(self.root, orient="horizontal")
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

            form = ttk.LabelFrame(self.root, text=" Neuer Eintrag ", padding=10)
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

            actions = ttk.Frame(self.root, padding=(10, 0, 10, 10))
            actions.pack(fill="x")
            ttk.Button(actions, text="Ausgewählten Eintrag löschen",
                       command=self.on_delete).pack(side="left")
            ttk.Button(actions, text="CSV-Export (Excel)",
                       command=self.on_export).pack(side="left", padx=8)

            self.status_var = tk.StringVar(value="")
            ttk.Label(self.root, textvariable=self.status_var, padding=(12, 2),
                      foreground="#555555").pack(fill="x")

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


def main():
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
