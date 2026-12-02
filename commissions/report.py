"""Prospetto Excel e salvataggio su database."""
from pathlib import Path

import pandas as pd
import yaml
from openpyxl.styles import Font
from sqlalchemy import create_engine

EURO = '#,##0.00 "€"'
COLONNE_EURO = {"importo", "provvigione_base", "storno", "storni", "provvigione_netta",
                "volume_valido", "maggiorazione_volume", "bonus_obiettivo", "totale"}


def write_excel(prospetto: pd.DataFrame, dettaglio: pd.DataFrame, rules: dict, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    regole = pd.DataFrame({"regole (da regole.yaml)": yaml.safe_dump(rules, allow_unicode=True).splitlines()})
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        prospetto.to_excel(xw, sheet_name="Prospetto", index=False)
        dettaglio.to_excel(xw, sheet_name="Dettaglio", index=False)
        regole.to_excel(xw, sheet_name="Regole", index=False)
        for ws in xw.sheets.values():
            headers = [c.value for c in ws[1]]
            for c in ws[1]:
                c.font = Font(bold=True)
            for idx, name in enumerate(headers, start=1):
                letter = ws.cell(row=1, column=idx).column_letter
                ws.column_dimensions[letter].width = max(12, len(str(name)) + 2)
                if name in COLONNE_EURO:
                    for row in ws.iter_rows(min_row=2, min_col=idx, max_col=idx):
                        row[0].number_format = EURO
            ws.freeze_panes = "A2"
    return path


def save_to_db(prospetto: pd.DataFrame, dettaglio: pd.DataFrame, url: str) -> None:
    if url.startswith("sqlite:///"):
        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(url)
    # Ricalcolo completo a ogni esecuzione: le tabelle vengono sostituite
    prospetto.to_sql("provvigioni_prospetto", engine, if_exists="replace", index=False)
    dettaglio.to_sql("provvigioni_dettaglio", engine, if_exists="replace", index=False)
    engine.dispose()
