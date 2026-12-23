"""Scheda Barca: migrazione da Odoo 12 a Odoo 18.

Eseguito DOPO il caricamento della nuova versione del modulo.
Completa e riallinea i dati arrivati da Odoo 12.
"""
import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})

    # 1. Campi memorizzati copiati dalla barca (modello, armatore, attuale).
    cr.execute("""
        UPDATE boat_hull_component c
           SET hull_product_id = h.product_id, owner_id = h.owner_id
          FROM boat_hull h
         WHERE c.hull_id = h.id
    """)
    cr.execute("""
        UPDATE boat_hull_ownership o
           SET hull_product_id = h.product_id,
               is_current = (o.date_end IS NULL)
          FROM boat_hull h
         WHERE o.hull_id = h.id
    """)

    # 2. Storico proprietari: le installazioni precedenti alla 12.0.1.0.2
    #    non lo avevano. L'armatore attuale diventa il primo proprietario.
    Ownership = env['boat.hull.ownership']
    hulls = env['boat.hull'].with_context(active_test=False).search(
        [('owner_id', '!=', False), ('ownership_ids', '=', False)])
    for hull in hulls:
        Ownership.create({
            'hull_id': hull.id,
            'partner_id': hull.owner_id.id,
            'date_start': hull.delivery_date or hull.create_date.date(),
        })
    if hulls:
        _logger.info("Scheda Barca: creato lo storico proprietari per %s barche",
                     len(hulls))

    # 3. Modelli di barca: ogni prodotto usato come modello in una scheda
    #    barca è un'imbarcazione, anche se in Odoo 12 la spunta mancava.
    Template = env['product.template'].with_context(active_test=False)
    hull_models = env['boat.hull'].with_context(active_test=False).search(
        []).product_id.product_tmpl_id
    missing = hull_models.filtered(lambda t: not t.is_boat)
    if missing:
        missing.write({'is_boat': True})
        _logger.info("Scheda Barca: %s prodotti segnati come imbarcazione: %s",
                     len(missing), ', '.join(missing.mapped('display_name')))

    #    I modelli di barca devono essere prodotti stoccabili (in Odoo 18
    #    è la spunta is_storable) con tracciabilità per numero di serie.
    boats = Template.search([('is_boat', '=', True), ('type', '=', 'consu')])
    not_storable = boats.filtered(lambda t: not t.is_storable)
    if not_storable:
        not_storable.write({'is_storable': True})
        _logger.info("Scheda Barca: %s modelli di barca resi stoccabili",
                     len(not_storable))
    untracked = boats.filtered(lambda t: t.tracking == 'none')
    if untracked:
        untracked.write({'tracking': 'serial'})
        _logger.info("Scheda Barca: %s modelli di barca impostati con "
                     "numero di serie", len(untracked))

    # 4. Riepilogo nel log, utile al consulente per il controllo.
    for model in ('boat.hull', 'boat.hull.component', 'boat.hull.ownership'):
        count = env[model].with_context(active_test=False).search_count([])
        _logger.info("Scheda Barca: %s record in %s dopo la migrazione",
                     count, model)
