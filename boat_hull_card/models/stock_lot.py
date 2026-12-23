from odoo import api, fields, models


class StockLot(models.Model):
    _inherit = 'stock.lot'

    is_boat = fields.Boolean(related='product_id.is_boat')
    boat_hull_ids = fields.One2many('boat.hull', 'lot_id', 'Scheda barca')
    installed_in_ids = fields.One2many(
        'boat.hull.component', 'lot_id', 'Installato su')
    installed_in_count = fields.Integer(compute='_compute_installed_in_count')

    @api.depends('installed_in_ids.state')
    def _compute_installed_in_count(self):
        for lot in self:
            lot.installed_in_count = len(lot.installed_in_ids.filtered(
                lambda c: c.state == 'installed'))

    def action_open_boat_hull(self):
        """Apre la scheda barca della matricola (la crea se manca)."""
        self.ensure_one()
        hull = self.env['boat.hull']._get_or_create_from_lot(self)
        return {
            'type': 'ir.actions.act_window',
            'name': hull.display_name,
            'res_model': 'boat.hull',
            'res_id': hull.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'current',
        }

    def action_view_installed_in(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'boat_hull_card.action_boat_hull_component')
        action['domain'] = [('lot_id', '=', self.id)]
        action['context'] = {}
        return action
