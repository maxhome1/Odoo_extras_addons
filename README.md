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

## Installazione

Copiare la cartella del modulo negli addon di Odoo (es. `/mnt/extra-addons`),
riavviare Odoo, aggiornare l'elenco app e installare. Dettagli nel README di
ogni modulo.

## Licenza

LGPL-3.0, vedi [LICENSE](LICENSE).
