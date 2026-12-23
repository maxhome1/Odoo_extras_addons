# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.addons import decimal_precision as dp
from odoo.exceptions import ValidationError


class BoatHullComponent(models.Model):
    _name = 'boat.hull.component'
    _description = 'Componente installato su barca'
    _order = 'state, position, id'
    _rec_name = 'product_id'

    hull_id = fields.Many2one(
        'boat.hull', 'Barca', required=True, ondelete='cascade', index=True)
    hull_product_id = fields.Many2one(
        related='hull_id.product_id', string='Modello barca',
        store=True, readonly=True)
    owner_id = fields.Many2one(
        related='hull_id.owner_id', string='Armatore',
        store=True, readonly=True)

    product_id = fields.Many2one(
        'product.product', 'Componente', required=True, index=True)
    lot_id = fields.Many2one(
        'stock.production.lot', 'Matricola / lotto', index=True)
    tracking = fields.Selection(related='product_id.tracking', readonly=True)
    qty = fields.Float(
        'Quantità', default=1.0,
        digits=dp.get_precision('Product Unit of Measure'))
    uom_id = fields.Many2one(
        related='product_id.uom_id', string='UdM', readonly=True)
    position = fields.Char(
        'Posizione a bordo', help='Es. "Motore SX", "Plancia", "Sala macchine"')

    install_date = fields.Date(
        'Data installazione', default=fields.Date.context_today)
    removal_date = fields.Date('Data rimozione')
    state = fields.Selection([
        ('installed', 'Installato'),
        ('removed', 'Rimosso'),
    ], string='Stato', default='installed', required=True, index=True)
    origin = fields.Selection([
        ('production', 'Produzione'),
        ('aftersales', 'Post-vendita'),
        ('historical', 'Storico (importato)'),
        ('manual', 'Manuale'),
    ], string='Origine', default='manual', required=True)

    production_id = fields.Many2one(
        'mrp.production', 'Ordine di produzione', readonly=True)
    repair_id = fields.Many2one(
        'repair.order', 'Installato con riparazione', readonly=True)
    removal_repair_id = fields.Many2one(
        'repair.order', 'Rimosso con riparazione', readonly=True)
    move_line_id = fields.Many2one(
        'stock.move.line', 'Riga di consumo', readonly=True, index=True,
        copy=False)
    note = fields.Text('Note')

    @api.constrains('lot_id', 'product_id')
    def _check_lot_product(self):
        for comp in self:
            if comp.lot_id and comp.lot_id.product_id != comp.product_id:
                raise ValidationError(_(
                    "La matricola %s non appartiene al prodotto %s.")
                    % (comp.lot_id.name, comp.product_id.display_name))

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.lot_id and self.lot_id.product_id != self.product_id:
            self.lot_id = False

    @api.multi
    def action_remove(self):
        self.write({
            'state': 'removed',
            'removal_date': fields.Date.context_today(self),
        })

    @api.multi
    def action_reinstall(self):
        self.write({'state': 'installed', 'removal_date': False})
