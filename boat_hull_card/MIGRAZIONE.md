# Scheda Barca – migrazione da Odoo 12 a Odoo 18 (OpenUpgrade)

Note per chi esegue la migrazione del database.

## In breve

Il modulo `boat_hull_card` **non va disinstallato** prima della migrazione:
lasciarlo installato nel database Odoo 12. Nei passaggi intermedi
(13 → 17) il suo codice può non essere presente: Odoo lo salta
("not installable, skipped") e lascia intatte le sue tabelle. Al passaggio
finale su Odoo 18 si mette questa versione negli addon e si aggiorna il
modulo: gli script in `migrations/18.0.1.0.0/` riallineano i dati.

> ⚠️ Disinstallare il modulo su Odoo 12 **cancella le tabelle** delle schede
> barca, dei componenti e dello storico proprietari.

## Procedura

1. **Prima di iniziare**, su Odoo 12, annotare i conteggi di controllo:

   ```sql
   SELECT 'barche', count(*) FROM boat_hull
   UNION ALL SELECT 'componenti', count(*) FROM boat_hull_component
   UNION ALL SELECT 'proprietari', count(*) FROM boat_hull_ownership;
   SELECT latest_version, state FROM ir_module_module WHERE name = 'boat_hull_card';
   ```

   (Se la tabella `boat_hull_ownership` non esiste, il modulo è una versione
   precedente alla 12.0.1.0.2: va bene lo stesso, lo storico viene creato
   dalla migrazione.)

2. **Passaggi intermedi OpenUpgrade 13 → 17**: nessuna azione sul modulo. Nel
   log compariranno avvisi per `boat_hull_card` non caricato: sono attesi.

3. **Passaggio a 18**: copiare la cartella `boat_hull_card` di questa
   versione (18.0.1.0.0) negli addon e lanciare l'aggiornamento
   (`-u all` oppure `-u boat_hull_card`).

4. **Controllo**: nel log devono comparire le righe

   ```
   Scheda Barca: pre-migrazione da 12.0.1.0.x
   Scheda Barca: rimosse N viste Odoo 12
   Scheda Barca: N prodotti segnati come imbarcazione: ...   (solo se servono)
   Scheda Barca: N record in boat.hull dopo la migrazione
   Scheda Barca: N record in boat.hull.component dopo la migrazione
   Scheda Barca: N record in boat.hull.ownership dopo la migrazione
   ```

   I conteggi devono corrispondere a quelli del punto 1.

## Cosa fanno gli script

**pre-migrate** (prima del caricamento della nuova versione)

- elimina le viste del modulo scritte per Odoo 12 (`tree`, `attrs`,
  `states`, `oe_chatter`), non valide in Odoo 18: vengono ricreate subito
  dai file della nuova versione; i dati non vengono toccati;
- converte l'anno di costruzione da numero a testo, se il database arriva
  dalla versione 12.0.1.0.0.

**post-migrate** (dopo il caricamento)

- riallinea i campi memorizzati copiati dalla barca (modello e armatore sui
  componenti, proprietario attuale nello storico);
- crea lo storico proprietari per le barche che non lo hanno (installazioni
  precedenti alla 12.0.1.0.2): l'armatore attuale diventa il primo
  proprietario, con data di inizio uguale alla data di consegna;
- segna come imbarcazione (`is_boat`) ogni prodotto usato come modello in
  una scheda barca, anche se in Odoo 12 la spunta mancava;
- si assicura che i modelli di barca siano prodotti stoccabili
  (`is_storable`) con tracciabilità per numero di serie, necessari in
  Odoo 18 per le matricole;
- scrive nel log i conteggi finali.

## Dipendenze da OpenUpgrade

Gli script si appoggiano alle trasformazioni standard di OpenUpgrade, che
conservano gli ID dei record:

- `stock.production.lot` → `stock.lot` (matricole di scafi e componenti);
- `repair.line` → movimenti di magazzino delle riparazioni;
- `account.invoice` → `account.move`;
- tipo prodotto `product` → `consu` + `is_storable`.

I campi aggiunti dal modulo su altre tabelle (`sale_order.boat_hull_id`,
`repair_order.boat_hull_id`, `product_template.is_boat`, tabella
`product_tmpl_boat_compat_rel`) restano nel database e vengono ripresi così
come sono.

## Rete di sicurezza

Prima della migrazione conviene esportare da Odoo 12 schede barca,
componenti e proprietari (Azione › Esporta, opzione "compatibile con
l'importazione"). Il modulo accetta in importazione gli stessi file anche su
Odoo 18.

## Collaudo eseguito

Migrazione simulata su Odoo 18.0 Community con database "come lasciato da
OpenUpgrade", partendo sia dalla 12.0.1.0.2 sia dalla 12.0.1.0.0: viste
Odoo 12 rimosse e ricreate, anno convertito, storico proprietari creato o
conservato con le date, componenti e collegamenti intatti, nessun errore.
