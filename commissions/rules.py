"""Caricamento e controllo delle regole YAML."""
from pathlib import Path

import yaml

REQUIRED = ("percentuale_prodotto", "scaglioni_volume", "bonus_obiettivo", "storno")


class RulesError(ValueError):
    pass


def load_rules(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        rules = yaml.safe_load(f)
    missing = [k for k in REQUIRED if k not in (rules or {})]
    if missing:
        raise RulesError(f"sezioni mancanti nel file regole: {', '.join(missing)}")
    if not rules["scaglioni_volume"] or rules["scaglioni_volume"][0]["da"] != 0:
        raise RulesError("il primo scaglione deve partire da 0")
    # Ordino gli scaglioni per soglia, così l'ordine nel file non conta
    rules["scaglioni_volume"] = sorted(rules["scaglioni_volume"], key=lambda s: s["da"])
    return rules


def volume_rate(volume: float, tiers: list[dict]) -> float:
    """Maggiorazione dello scaglione più alto raggiunto dal volume."""
    rate = 0.0
    for tier in tiers:
        if volume >= tier["da"]:
            rate = tier["maggiorazione"]
    return rate
