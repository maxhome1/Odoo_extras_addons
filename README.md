# Moduli Odoo – Cantieri Navali Casa

Moduli personalizzati per il gestionale Odoo di Cantieri Navali Casa (CasaYachts).

Ogni branch corrisponde a una versione di Odoo:

| Branch | Versione Odoo |
|---|---|
| `12.0` | Odoo 12.0 Community |
| `18.0` | Odoo 18.0 Community |

## Moduli

| Modulo | Descrizione |
|---|---|
| [`boat_hull_card`](boat_hull_card/) | **Scheda Barca**: una scheda per ogni scafo, legata alla matricola. Componenti installati (come costruita e come mantenuta), riparazioni, ricambi venduti, fatture e storico proprietari. |

## Strumenti

| File | Uso |
|---|---|
| `tools/Import_storico_Scheda_Barca.xlsx` | Modello Excel per importare matricole, schede barca, componenti e proprietari precedenti delle barche già consegnate. |
| `tools/migra_schede_barca.py` | Copia via XML-RPC i dati di Scheda Barca da un Odoo 12 a un Odoo 18 (modalità prova e `--esegui`, rilanciabile senza doppioni). Compila anche il campo Barca nei preventivi già presenti in Odoo 18; con `--solo-preventivi` esegue solo questo passo. Prima dell'uso impostare indirizzi, database e utenti in cima al file. |

## Passaggio da Odoo 12 a Odoo 18

- **Migrazione del database con OpenUpgrade**: il modulo contiene gli script
  di migrazione; procedura in [`boat_hull_card/MIGRAZIONE.md`](boat_hull_card/MIGRAZIONE.md).
- **Copia dei dati in un database Odoo 18 nuovo**: `tools/migra_schede_barca.py`.

## Installazione

Copiare la cartella del modulo negli addon di Odoo (es. `/mnt/extra-addons`),
riavviare Odoo, aggiornare l'elenco app e installare. Dettagli nel README di
ogni modulo.

## Licenza

LGPL-3.0, vedi [LICENSE](LICENSE).
