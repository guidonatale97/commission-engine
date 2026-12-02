"""Calcolo delle provvigioni: dettaglio per contratto e prospetto per agente e mese."""
import pandas as pd

from commissions.rules import volume_rate

COLONNE_CONTRATTI = ["id_contratto", "agente", "prodotto", "data_firma", "importo", "data_annullamento"]


def prepare(contratti: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in COLONNE_CONTRATTI if c not in contratti.columns]
    if missing:
        raise ValueError(f"colonne mancanti nel file contratti: {', '.join(missing)}")
    df = contratti[COLONNE_CONTRATTI].copy()
    df["data_firma"] = pd.to_datetime(df["data_firma"])
    df["data_annullamento"] = pd.to_datetime(df["data_annullamento"])
    df["prodotto"] = df["prodotto"].str.strip().str.upper()
    df["importo"] = df["importo"].astype(float)
    return df


def calcola_dettaglio(contratti: pd.DataFrame, rules: dict) -> pd.DataFrame:
    """Una riga per contratto con ogni passaggio del calcolo, per poterlo verificare."""
    df = prepare(contratti)
    perc = rules["percentuale_prodotto"]
    unknown = sorted(set(df["prodotto"]) - set(perc))
    if unknown:  # meglio fermarsi che pagare 0 senza accorgersene
        raise ValueError(f"prodotti senza percentuale nelle regole: {', '.join(unknown)}")

    giorni = rules["storno"]["giorni"]
    df["mese"] = df["data_firma"].dt.strftime("%Y-%m")
    df["percentuale"] = df["prodotto"].map(perc)
    df["provvigione_base"] = (df["importo"] * df["percentuale"]).round(2)
    df["giorni_ad_annullamento"] = (df["data_annullamento"] - df["data_firma"]).dt.days
    df["stornato"] = df["giorni_ad_annullamento"].le(giorni).fillna(False).astype(bool)
    df["storno"] = (-df["provvigione_base"]).where(df["stornato"], 0.0)
    df["provvigione_netta"] = df["provvigione_base"] + df["storno"]
    df["nota"] = df.apply(
        lambda r: f"annullato dopo {int(r.giorni_ad_annullamento)} gg (<= {giorni}): stornato"
        if r.stornato else
        (f"annullato dopo {int(r.giorni_ad_annullamento)} gg (> {giorni}): provvigione confermata"
         if pd.notna(r.giorni_ad_annullamento) else ""),
        axis=1,
    )
    df["data_firma"] = df["data_firma"].dt.date
    df["data_annullamento"] = df["data_annullamento"].dt.date
    return df.sort_values(["agente", "mese", "id_contratto"]).reset_index(drop=True)


def calcola_prospetto(dettaglio: pd.DataFrame, rules: dict) -> pd.DataFrame:
    """Aggrega per agente e mese e applica scaglioni di volume e bonus obiettivo."""
    validi = dettaglio.assign(
        importo_valido=dettaglio["importo"].where(~dettaglio["stornato"], 0.0),
        valido=~dettaglio["stornato"],
    )
    p = validi.groupby(["agente", "mese"], as_index=False).agg(
        contratti_totali=("id_contratto", "count"),
        contratti_validi=("valido", "sum"),
        volume_valido=("importo_valido", "sum"),
        provvigione_base=("provvigione_base", "sum"),
        storni=("storno", "sum"),
    )
    p[["volume_valido", "provvigione_base", "storni"]] = p[["volume_valido", "provvigione_base", "storni"]].round(2)
    tiers, bonus = rules["scaglioni_volume"], rules["bonus_obiettivo"]
    p["maggiorazione_volume_%"] = p["volume_valido"].map(lambda v: volume_rate(v, tiers) * 100)
    p["maggiorazione_volume"] = (p["volume_valido"] * p["maggiorazione_volume_%"] / 100).round(2)
    p["bonus_obiettivo"] = p["contratti_validi"].map(
        lambda n: float(bonus["importo"]) if n >= bonus["contratti_minimi"] else 0.0
    )
    p["totale"] = (p["provvigione_base"] + p["storni"] + p["maggiorazione_volume"]
                   + p["bonus_obiettivo"]).round(2)
    return p
