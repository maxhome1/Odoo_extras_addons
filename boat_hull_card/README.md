# Scheda Barca (`boat_hull_card`) – Odoo 18.0

Una scheda per ogni scafo, legata alla matricola del prodotto finito. Raccoglie
i componenti installati (come costruita + come mantenuta), le riparazioni, le
vendite di ricambi e le fatture.

## Dipendenze

Moduli Odoo (tutti standard Community 18):
`base`, `mail`, `product`, `uom`, `stock`, `mrp`, `repair`, `account`,
`sale`, `sale_stock`.

Per passare da Odoo 12 vedi `MIGRAZIONE.md`.

Nessuna libreria Python esterna. È compatibile con la localizzazione OCA
l10n-italy (non tocca la fatturazione elettronica).

## Installazione

1. Copia la cartella `boat_hull_card` dentro gli addon di Odoo 18.
2. Riavvia Odoo.
3. Attiva la modalità sviluppatore › Applicazioni › *Aggiorna elenco app*.
4. Cerca "Scheda Barca" e installa (su un database migrato da Odoo 12:
   *Aggiorna*, non installare di nuovo).

> Consiglio: prova prima su una copia del database.

## Configurazione

1. **Modello barca** (es. Casa 54'HT): spunta *È un'imbarcazione*, tipo
   *Merci* con *Traccia inventario* attivo, tracciabilità *Per numero di
   serie univoco*. Attiva *Lotti e numeri di serie* nelle impostazioni di
   Inventario.
   Menu: Barche › Configurazione › Modelli di barca.
2. **Componenti da seguire** (motori, generatori, elettronica, thruster…):
   tracciabilità per serie o per lotto. Viteria e consumabili: nessuna
   tracciabilità, così non finiscono nella scheda.
3. **Ricambi**: nella scheda prodotto, scheda *Compatibilità barche*, indica i
   modelli su cui si montano.

## Come funziona

| Evento | Effetto sulla scheda barca |
|---|---|
| Chiusura ordine di produzione di un modello barca | Crea la scheda (se manca) e importa i componenti tracciati consumati, con matricola, data e ordine di produzione |
| Pulsante *Aggiorna da produzione* | Reimporta solo le righe mancanti (niente duplicati) |
| Riparazione chiusa, parte *Aggiungi* | Nuovo componente installato, origine *Post-vendita* |
| Riparazione chiusa, parte *Rimuovi* o *Ricicla* | Il componente corrispondente passa a *Rimosso* (resta nello storico) |
| Cambio dell'armatore | Chiude il proprietario precedente e apre il nuovo nello storico |
| Ordine di vendita con campo *Barca* | Compare tra le vendite e le fatture della barca |

La riparazione può essere fatta sulla barca intera (prodotto = modello,
matricola = scafo), su un componente, oppure senza prodotto indicando solo
la barca nel campo *Barca*.

Dalla scheda **matricola** (Inventario › Prodotti › Lotti/Numeri di serie):
* matricola di uno scafo: pulsante *Scheda barca* (la crea se non esiste);
* matricola di un componente: pulsante *Installato su* (su quale barca è montato).

## Barche già consegnate (storico)

1. Crea la matricola dello scafo e apri *Scheda barca* dal suo pulsante,
   oppure crea la scheda da Barche › Schede barca.
2. Importa i componenti da Barche › Componenti installati › ⚙ ›
   Importa record, con colonne: `Barca`, `Componente`, `Matricola / lotto`,
   `Posizione a bordo`, `Quantità`, `Data installazione`, `Origine`
   (= `Storico (importato)`). Le matricole dei componenti devono esistere
   prima dell'import.

## Testato

Su Odoo 18.0 Community pulito: installazione, produzione dello scafo con
2 motori a matricola, scheda creata in automatico, riparazione con
sostituzione di un motore, ordine di vendita, storico proprietari, import
dei 4 fogli del file Excel. Migrazione da Odoo 12 simulata: vedi
`MIGRAZIONE.md`.
