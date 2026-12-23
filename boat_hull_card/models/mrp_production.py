from odoo import models


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    def button_mark_done(self):
        res = super().button_mark_done()
        # Se Odoo apre una procedura guidata (es. ordine residuo) gli ordini
        # non sono ancora chiusi: la sincronizzazione avverrà alla conferma.
        self._boat_hull_sync()
        return res

    def _boat_hull_sync(self):
        """Per ogni scafo prodotto: crea la scheda barca (se manca) e
        importa i componenti tracciati consumati."""
        Hull = self.env['boat.hull']
        for production in self.filtered(
                lambda p: p.state == 'done' and p.product_id.is_boat):
            lots = production.lot_producing_id
            lots |= production.move_finished_ids.filtered(
                lambda m: m.product_id == production.product_id
            ).move_line_ids.filtered(
                lambda l: l.state == 'done' and l.lot_id
            ).lot_id
            for lot in lots:
                Hull._get_or_create_from_lot(lot).action_sync_from_production()
