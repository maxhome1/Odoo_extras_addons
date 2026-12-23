# Scheda Barca (`boat_hull_card`) – Odoo 12.0

Una scheda per ogni scafo, legata alla matricola del prodotto finito. Raccoglie
i componenti installati (come costruita + come mantenuta), le riparazioni, le
vendite di ricambi e le fatture.

## Dipendenze

Moduli Odoo (tutti standard Community 12):
`base`, `mail`, `product`, `uom`, `decimal_precision`, `stock`, `mrp`,
`repair`, `account`, `sale`, `sale_stock`.

Nessuna libreria Python esterna. È compatibile con la localizzazione OCA
l10n-italy (non tocca la fatturazione elettronica).

## Installazione (Docker su QNAP)

1. Copia la cartella `boat_hull_card` dentro gli addon del container
   (`/mnt/extra-addons`).
2. Riavvia il container Odoo.
3. Attiva la modalità sviluppatore › Applicazioni › *Aggiorna elenco app*.
4. Cerca "Scheda Barca" e installa.

> Consiglio: prova prima su una copia del database.

## Configurazione

1. **Modello barca** (es. Casa 54'HT): spunta *È un'imbarcazione*, tipo
   *Prodotto stoccabile*, tracciabilità *Per numero di serie univoco*.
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
| Riparazione chiusa, riga *Aggiungi* | Nuovo componente installato, origine *Post-vendita* |
| Riparazione chiusa, riga *Rimuovi* | Il componente corrispondente passa a *Rimosso* (resta nello storico) |
| Ordine di vendita con campo *Barca* | Compare tra le vendite e le fatture della barca |

La riparazione può essere fatta sulla barca intera (prodotto = modello,
matricola = scafo) oppure su un componente, indicando la barca nel campo
*Barca*.

Dalla scheda **matricola** (Magazzino › Matricole/lotti):
* matricola di uno scafo: pulsante *Scheda barca* (la crea se non esiste);
* matricola di un componente: pulsante *Installato su* (su quale barca è montato).

## Storico proprietari

Quando cambi l'armatore di una barca, il proprietario precedente viene chiuso
(data di fine) e se ne apre uno nuovo; il campo *Armatore dal* permette di
indicare la data reale. La scheda *Proprietari* della barca mostra tutto lo
storico, modificabile a mano. Nell'anagrafica del contatto compaiono il
pulsante e la scheda *Barche* (attuali e passate).

## Barche già consegnate (storico)

1. Crea la matricola dello scafo e apri *Scheda barca* dal suo pulsante,
   oppure crea la scheda da Barche › Schede barca.
2. Importa i componenti da Barche › Componenti installati › Preferiti ›
   Importa, con colonne: `Barca`, `Componente`, `Matricola / lotto`,
   `Posizione a bordo`, `Quantità`, `Data installazione`, `Origine`
   (= `Storico (importato)`). Le matricole dei componenti devono esistere
   prima dell'import.

Il modello pronto da compilare è `tools/Import_storico_Scheda_Barca.xlsx`
(4 fogli: matricole, schede barca, componenti, proprietari precedenti).

## Testato

Installazione e flusso completo su Odoo 12.0 Community pulito: produzione
dello scafo con 2 motori a matricola, scheda creata in automatico,
riparazione con sostituzione di un motore, collegamento con l'ordine di
vendita.
