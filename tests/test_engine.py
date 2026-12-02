from pathlib import Path

import pandas as pd
import pytest
from openpyxl import load_workbook

from commissions.engine import calcola_dettaglio, calcola_prospetto
from commissions.report import write_excel
from commissions.rules import RulesError, load_rules, volume_rate

RULES = {
    "percentuale_prodotto": {"LUCE": 0.05, "GAS": 0.04},
    "scaglioni_volume": [
        {"da": 0, "maggiorazione": 0.0},
        {"da": 10000, "maggiorazione": 0.01},
        {"da": 25000, "maggiorazione": 0.02},
    ],
    "bonus_obiettivo": {"contratti_minimi": 3, "importo": 300},
    "storno": {"giorni": 30},
}


def contratto(cid, importo=1000, prodotto="LUCE", firma="2026-09-10", annullamento=None, agente="A"):
    return {"id_contratto": cid, "agente": agente, "prodotto": prodotto, "data_firma": firma,
            "importo": importo, "data_annullamento": annullamento}


def run(*rows):
    dettaglio = calcola_dettaglio(pd.DataFrame(list(rows)), RULES)
    return dettaglio, calcola_prospetto(dettaglio, RULES)


def test_percentuale_per_prodotto():
    dettaglio, _ = run(contratto("1", 1000, "LUCE"), contratto("2", 1000, "gas "))
    assert dettaglio["provvigione_base"].tolist() == [50.0, 40.0]


def test_prodotto_senza_regola_blocca_il_calcolo():
    with pytest.raises(ValueError, match="FIBRA"):
        run(contratto("1", prodotto="FIBRA"))


@pytest.mark.parametrize("volume, attesa", [(0, 0.0), (9999.99, 0.0), (10000, 0.01), (24999, 0.01), (25000, 0.02)])
def test_scaglioni_soglie_incluse(volume, attesa):
    assert volume_rate(volume, RULES["scaglioni_volume"]) == attesa


def test_maggiorazione_volume_sul_volume_valido():
    _, p = run(contratto("1", 6000), contratto("2", 6000))
    row = p.iloc[0]
    assert row["volume_valido"] == 12000
    assert row["maggiorazione_volume"] == 120.0  # 1% di 12.000


def test_bonus_obiettivo_raggiunto_e_non_raggiunto():
    _, p = run(contratto("1"), contratto("2"), contratto("3"),
               contratto("4", agente="B"), contratto("5", agente="B"))
    bonus = dict(zip(p["agente"], p["bonus_obiettivo"]))
    assert bonus == {"A": 300.0, "B": 0.0}


@pytest.mark.parametrize("annullamento, stornato", [
    ("2026-09-20", True),   # 10 giorni
    ("2026-10-10", True),   # esattamente 30 giorni: incluso
    ("2026-10-11", False),  # 31 giorni
    (None, False),
])
def test_storno_entro_n_giorni(annullamento, stornato):
    dettaglio, _ = run(contratto("1", 1000, firma="2026-09-10", annullamento=annullamento))
    row = dettaglio.iloc[0]
    assert bool(row["stornato"]) is stornato
    assert row["provvigione_netta"] == (0.0 if stornato else 50.0)


def test_contratto_stornato_non_conta_per_bonus_e_volume():
    _, p = run(contratto("1", 6000), contratto("2", 6000), contratto("3", 6000, annullamento="2026-09-15"))
    row = p.iloc[0]
    assert row["contratti_validi"] == 2
    assert row["volume_valido"] == 12000
    assert row["bonus_obiettivo"] == 0.0
    # base 900 - storno 300 + 1% di 12.000
    assert row["totale"] == 900 - 300 + 120


def test_prospetto_separato_per_mese():
    _, p = run(contratto("1", firma="2026-09-30"), contratto("2", firma="2026-10-01"))
    assert p["mese"].tolist() == ["2026-09", "2026-10"]


def test_regole_incomplete(tmp_path):
    f = tmp_path / "regole.yaml"
    f.write_text("percentuale_prodotto:\n  LUCE: 0.05\n")
    with pytest.raises(RulesError):
        load_rules(f)


def test_file_regole_del_progetto_valido():
    rules = load_rules(Path(__file__).resolve().parents[1] / "regole.yaml")
    assert rules["storno"]["giorni"] == 30


def test_excel_con_tre_fogli(tmp_path):
    dettaglio, prospetto = run(contratto("1"))
    path = write_excel(prospetto, dettaglio, RULES, tmp_path / "p.xlsx")
    assert load_workbook(path).sheetnames == ["Prospetto", "Dettaglio", "Regole"]
