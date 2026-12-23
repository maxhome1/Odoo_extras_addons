from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    boat_ownership_ids = fields.One2many(
        'boat.hull.ownership', 'partner_id', 'Barche possedute')
    boat_count = fields.Integer(compute='_compute_boat_count')

    def _compute_boat_count(self):
        Ownership = self.env['boat.hull.ownership'].sudo()
        for partner in self:
            partner.boat_count = len(Ownership.search(
                [('partner_id', 'child_of', partner.id)]).hull_id)

    def action_view_boats(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'boat_hull_card.action_boat_hull_ownership')
        action['domain'] = [('partner_id', 'child_of', self.id)]
        action['context'] = {'default_partner_id': self.id}
        return action
