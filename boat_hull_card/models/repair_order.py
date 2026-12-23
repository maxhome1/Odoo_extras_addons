from odoo import api, fields, models, _


class RepairOrder(models.Model):
    _inherit = 'repair.order'

    boat_hull_id = fields.Many2one(
        'boat.hull', 'Barca', index=True,
        help="Barca su cui si interviene. Si può riparare la barca intera "
             "(prodotto = modello, matricola = scafo), un singolo "
             "componente, oppure indicare solo la barca: in tutti i casi "
             "le parti aggiunte/rimosse aggiornano la scheda barca.")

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

    def action_repair_done(self):
        res = super().action_repair_done()
        self._boat_hull_update_components()
        return res

    def _boat_hull_update_components(self):
        """Ricambi aggiunti -> componenti installati; parti rimosse o
        riciclate -> componenti rimossi (restano nello storico)."""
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
            moves = repair.move_ids.filtered(lambda m: m.state == 'done')
            for move in moves:
                # Una riga per matricola; senza matricola, una riga per movimento
                lines = move.move_line_ids.filtered(lambda l: l.quantity)
                entries = [(l.lot_id, l.quantity) for l in lines if l.lot_id] \
                    or [(self.env['stock.lot'], move.quantity)]
                for lot, qty in entries:
                    if move.repair_line_type == 'add':
                        Component.create({
                            'hull_id': hull.id,
                            'product_id': move.product_id.id,
                            'lot_id': lot.id,
                            'qty': qty,
                            'install_date': today,
                            'origin': 'aftersales',
                            'repair_id': repair.id,
                        })
                    elif move.repair_line_type in ('remove', 'recycle'):
                        domain = [
                            ('hull_id', '=', hull.id),
                            ('product_id', '=', move.product_id.id),
                            ('state', '=', 'installed'),
                        ]
                        if lot:
                            domain.append(('lot_id', '=', lot.id))
                        comp = Component.search(
                            domain, order='install_date desc, id desc', limit=1)
                        if comp:
                            comp.write({
                                'state': 'removed',
                                'removal_date': today,
                                'removal_repair_id': repair.id,
                            })
            hull.message_post(body=_(
                "Componenti aggiornati dalla riparazione %s.", repair.name))
