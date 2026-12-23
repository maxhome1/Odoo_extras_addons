# -*- coding: utf-8 -*-
from odoo import api, fields, models


class RepairOrder(models.Model):
    _inherit = 'repair.order'

    boat_hull_id = fields.Many2one(
        'boat.hull', 'Barca', index=True,
        help="Barca su cui si interviene. Si può riparare la barca intera "
             "(prodotto = modello, matricola = scafo) oppure un singolo "
             "componente: in entrambi i casi le parti aggiunte/rimosse "
             "aggiornano la scheda barca.")

    # Il modulo standard azzera la matricola quando cambia il prodotto:
    # se il prodotto e' il modello della barca selezionata, la ripristiniamo.
    @api.onchange('product_id')
    def onchange_product_id(self):
        parent = getattr(super(RepairOrder, self), 'onchange_product_id', None)
        res = parent() if parent else None
        hull = self.boat_hull_id
        if hull and self.product_id == hull.product_id and not self.lot_id:
            self.lot_id = hull.lot_id
        return res

    @api.onchange('boat_hull_id')
    def _onchange_boat_hull_id(self):
        hull = self.boat_hull_id
        if not hull:
            return
        if not self.product_id:
            self.product_id = hull.product_id
        if self.product_id == hull.product_id:
            self.lot_id = hull.lot_id
        if not self.partner_id and hull.owner_id:
            self.partner_id = hull.owner_id

    @api.onchange('lot_id')
    def _onchange_lot_id_boat_hull(self):
        if self.lot_id and self.lot_id.is_boat and not self.boat_hull_id:
            hull = self.env['boat.hull'].search(
                [('lot_id', '=', self.lot_id.id)], limit=1)
            if hull:
                self.boat_hull_id = hull

    @api.multi
    def action_repair_done(self):
        res = super(RepairOrder, self).action_repair_done()
        self._boat_hull_update_components()
        return res

    def _boat_hull_update_components(self):
        Hull = self.env['boat.hull']
        Component = self.env['boat.hull.component']
        today = fields.Date.context_today(self)
        for repair in self:
            hull = repair.boat_hull_id
            if not hull and repair.lot_id:
                hull = Hull.search([('lot_id', '=', repair.lot_id.id)], limit=1)
                if hull:
                    repair.boat_hull_id = hull
            if not hull:
                continue
            for op in repair.operations:
                if op.type == 'add':
                    Component.create({
                        'hull_id': hull.id,
                        'product_id': op.product_id.id,
                        'lot_id': op.lot_id.id,
                        'qty': op.product_uom_qty,
                        'install_date': today,
                        'origin': 'aftersales',
                        'repair_id': repair.id,
                    })
                elif op.type == 'remove':
                    domain = [
                        ('hull_id', '=', hull.id),
                        ('product_id', '=', op.product_id.id),
                        ('state', '=', 'installed'),
                    ]
                    if op.lot_id:
                        domain.append(('lot_id', '=', op.lot_id.id))
                    comp = Component.search(
                        domain, order='install_date desc, id desc', limit=1)
                    if comp:
                        comp.write({
                            'state': 'removed',
                            'removal_date': today,
                            'removal_repair_id': repair.id,
                        })
            hull.message_post(body="Componenti aggiornati dalla riparazione %s."
                              % repair.name)
