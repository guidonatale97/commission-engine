# commission-engine

Motore di calcolo delle **provvigioni degli agenti di vendita**: legge un file di contratti, applica regole configurabili in YAML e produce un prospetto Excel per agente e mese, con il **dettaglio di ogni calcolo** per poterlo verificare.

> Tutti i dati sono inventati e generati da `generate_data.py` con seed fisso.

## Il problema

Il calcolo delle provvigioni a mano su Excel è lento e difficile da controllare: le regole cambiano spesso (percentuali, soglie, bonus) e ogni contestazione di un agente richiede di ricostruire il calcolo. Servono quindi:

- regole **fuori dal codice**, modificabili senza programmare;
- un risultato **verificabile riga per riga**;
- test che garantiscano che ogni regola funziona come scritto, soglie comprese.

## Regole supportate (`regole.yaml`)

| Regola | Come funziona |
|---|---|
| Percentuale per prodotto | provvigione base = importo del contratto × percentuale del prodotto |
| Scaglioni per volume | sul volume mensile valido dell'agente si applica la maggiorazione dello scaglione più alto raggiunto (soglia inclusa) |
| Bonus obiettivo | importo fisso se nel mese l'agente ha almeno N contratti validi |
| Storno | se il contratto è annullato entro N giorni dalla firma (inclusi) la provvigione viene stornata e il contratto non conta per volume e bonus |

## Architettura

```
 data/contratti.csv      regole.yaml
         │                    │
         │               load_rules()       controlla le sezioni, ordina gli scaglioni
         ▼                    │
 calcola_dettaglio() ◄────────┘             una riga per contratto: percentuale, base, storno, netto, nota
         │
 calcola_prospetto()                        per agente e mese: volume, scaglione, bonus, totale
         │
         ├──► output/provvigioni.xlsx        fogli Prospetto, Dettaglio, Regole
         └──► database (DATABASE_URL)        tabelle provvigioni_prospetto e provvigioni_dettaglio
```

| File | Ruolo |
|---|---|
| `regole.yaml` | Le regole di calcolo |
| `commissions/rules.py` | Caricamento e controllo delle regole, scelta dello scaglione |
| `commissions/engine.py` | Calcolo del dettaglio per contratto e del prospetto per agente/mese |
| `commissions/report.py` | Excel formattato e salvataggio su database |
| `commissions/main.py` | Punto di ingresso da riga di comando |
| `generate_data.py` | Crea 240 contratti finti su 3 mesi |
| `tests/` | Test con pytest: ogni regola, soglie comprese |

## Come eseguirlo

Con Python 3.11:

```bash
pip install -r requirements.txt
python generate_data.py
python -m commissions.main
```

Il prospetto viene salvato in `output/provvigioni.xlsx`. I test si lanciano con `pytest`.

Per salvare i risultati su PostgreSQL copia `.env.example` in `.env` e imposta `DATABASE_URL` (serve anche `pip install psycopg2-binary`).

## Scelte tecniche

- **Regole in YAML, logica in Python**: chi gestisce le provvigioni cambia una percentuale senza toccare il codice; il foglio "Regole" dell'Excel riporta le regole usate, così ogni prospetto è riproducibile.
- **Dettaglio prima del prospetto**: il prospetto è solo la somma del dettaglio, quindi ogni euro è riconducibile a un contratto.
- **Fermarsi sugli errori di configurazione**: un prodotto senza percentuale blocca il calcolo invece di produrre silenziosamente una provvigione a zero.
- **Storno nello stesso mese della firma**: scelta semplice e trasparente; il contratto stornato resta visibile nel dettaglio con base, storno e nota.
- **Arrotondamento a 2 decimali per contratto**, poi somma: è il modo in cui il calcolo viene di solito ricontrollato a mano.

## Possibili miglioramenti

- Storno nel mese dell'annullamento, per gestire i mesi già liquidati.
- Regole con data di validità (storico delle percentuali).
- Importi in `Decimal` invece di `float` per eliminare ogni errore di arrotondamento.
- Validazione delle regole con uno schema (es. pydantic).
