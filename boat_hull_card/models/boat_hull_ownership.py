# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class BoatHullOwnership(models.Model):
    _name = 'boat.hull.ownership'
    _description = 'Storico proprietari barca'
    _order = 'date_start desc, id desc'
    _rec_name = 'partner_id'

    hull_id = fields.Many2one(
        'boat.hull', 'Barca', required=True, ondelete='cascade', index=True)
    hull_product_id = fields.Many2one(
        related='hull_id.product_id', string='Modello barca',
        store=True, readonly=True)
    partner_id = fields.Many2one(
        'res.partner', 'Proprietario', required=True, index=True)
    date_start = fields.Date('Dal')
    date_end = fields.Date('Al')
    is_current = fields.Boolean(
        'Attuale', compute='_compute_is_current', store=True)
    note = fields.Char(
        'Note', help='Es. atto di vendita, broker, società di leasing')

    @api.depends('date_end')
    def _compute_is_current(self):
        for line in self:
            line.is_current = not line.date_end

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for line in self:
            if line.date_start and line.date_end \
                    and line.date_end < line.date_start:
                raise ValidationError(_(
                    "La data di fine possesso non può precedere quella "
                    "di inizio (%s).") % line.partner_id.display_name)

    @api.constrains('hull_id', 'date_end')
    def _check_single_current(self):
        for hull in self.mapped('hull_id'):
            if len(hull.ownership_ids.filtered(lambda l: not l.date_end)) > 1:
                raise ValidationError(_(
                    "La barca %s ha più di un proprietario attuale: "
                    "indica la data di fine per i proprietari precedenti.")
                    % hull.display_name)
