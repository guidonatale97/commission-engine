"""Genera un file di contratti finti (seed fisso) per 5 agenti su 3 mesi."""
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SEED = 2026
AGENTI = ["AG01 Bianchi", "AG02 Ferri", "AG03 Galli", "AG04 Moretti", "AG05 Conti"]
PRODOTTI = {"LUCE": (600, 1800), "GAS": (500, 1500), "DUAL": (1200, 3200), "FIBRA": (300, 600)}


def main(path="data/contratti.csv"):
    rng = random.Random(SEED)
    rows = []
    for n in range(1, 241):
        firma = date(2026, 8, 1) + timedelta(days=rng.randint(0, 91))  # agosto-ottobre
        prodotto = rng.choice(list(PRODOTTI))
        low, high = PRODOTTI[prodotto]
        annullamento = None
        if rng.random() < 0.12:  # circa 1 contratto su 8 viene annullato
            annullamento = firma + timedelta(days=rng.randint(3, 90))
        rows.append({
            "id_contratto": f"C{n:05d}",
            # Il primo agente è più produttivo, così almeno lui raggiunge gli scaglioni alti
            "agente": AGENTI[0] if rng.random() < 0.3 else rng.choice(AGENTI[1:]),
            "prodotto": prodotto,
            "data_firma": firma.isoformat(),
            "importo": round(rng.uniform(low, high), 2),
            "data_annullamento": annullamento.isoformat() if annullamento else None,
        })
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False)
    print(f"{len(rows)} contratti salvati in {path}")


if __name__ == "__main__":
    main()
