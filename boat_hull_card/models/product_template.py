# -*- coding: utf-8 -*-
from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    is_boat = fields.Boolean(
        string="È un'imbarcazione",
        help="Se attivo, ogni matricola di questo prodotto ha una scheda "
             "barca, creata in automatico alla chiusura dell'ordine di "
             "produzione.")
    compatible_boat_tmpl_ids = fields.Many2many(
        'product.template',
        'product_tmpl_boat_compat_rel', 'part_tmpl_id', 'boat_tmpl_id',
        string='Modelli compatibili',
        domain=[('is_boat', '=', True)],
        help="Modelli di barca su cui questo ricambio/accessorio può "
             "essere montato.")
