"""Punto di ingresso: python -m commissions.main [--contratti ...] [--regole ...] [--output ...]"""
import argparse
import os

import pandas as pd
from dotenv import load_dotenv

from commissions.engine import calcola_dettaglio, calcola_prospetto
from commissions.report import save_to_db, write_excel
from commissions.rules import load_rules


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Calcola le provvigioni degli agenti.")
    parser.add_argument("--contratti", default="data/contratti.csv")
    parser.add_argument("--regole", default="regole.yaml")
    parser.add_argument("--output", default="output/provvigioni.xlsx")
    args = parser.parse_args()

    rules = load_rules(args.regole)
    contratti = pd.read_csv(args.contratti)
    dettaglio = calcola_dettaglio(contratti, rules)
    prospetto = calcola_prospetto(dettaglio, rules)

    path = write_excel(prospetto, dettaglio, rules, args.output)
    save_to_db(prospetto, dettaglio, os.getenv("DATABASE_URL", "sqlite:///data/provvigioni.db"))

    print(prospetto[["agente", "mese", "contratti_validi", "volume_valido", "totale"]].to_string(index=False))
    print(f"\nTotale provvigioni: {prospetto['totale'].sum():,.2f} €")
    print(f"Prospetto salvato in {path}")


if __name__ == "__main__":
    main()
