# -*- coding: utf-8 -*-
from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    boat_hull_id = fields.Many2one(
        'boat.hull', 'Barca', index=True, track_visibility='onchange',
        readonly=True,
        states={'draft': [('readonly', False)], 'sent': [('readonly', False)]},
        help="Barca a cui sono destinati i ricambi/accessori dell'ordine.")

    @api.onchange('boat_hull_id')
    def _onchange_boat_hull_id(self):
        owner = self.boat_hull_id.owner_id
        if owner and not self.partner_id:
            self.partner_id = owner
