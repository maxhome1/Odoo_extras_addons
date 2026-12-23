# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    boat_ownership_ids = fields.One2many(
        'boat.hull.ownership', 'partner_id', 'Barche possedute')
    boat_count = fields.Integer(compute='_compute_boat_count')

    def _compute_boat_count(self):
        Ownership = self.env['boat.hull.ownership'].sudo()
        for partner in self:
            partner.boat_count = len(Ownership.search(
                [('partner_id', 'child_of', partner.id)]).mapped('hull_id'))

    @api.multi
    def action_view_boats(self):
        self.ensure_one()
        action = self.env.ref(
            'boat_hull_card.action_boat_hull_ownership').read()[0]
        action['domain'] = [('partner_id', 'child_of', self.id)]
        action['context'] = {'default_partner_id': self.id}
        return action
