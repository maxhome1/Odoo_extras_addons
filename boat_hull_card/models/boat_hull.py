from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class BoatHull(models.Model):
    _name = 'boat.hull'
    _description = 'Scheda barca'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'build_year desc, id desc'
    _rec_names_search = ['name', 'hin', 'lot_id.name']

    name = fields.Char('Nome imbarcazione', tracking=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company', 'Azienda', default=lambda self: self.env.company)

    # --- Scafo -------------------------------------------------------------
    product_id = fields.Many2one(
        'product.product', 'Modello', required=True, index=True,
        domain=[('is_boat', '=', True)], tracking=True)
    lot_id = fields.Many2one(
        'stock.lot', 'Matricola scafo', required=True, index=True,
        ondelete='restrict', copy=False, tracking=True)
    hin = fields.Char('HIN / CIN', copy=False, tracking=True)
    registration = fields.Char('Iscrizione / targa')
    # Testo a 4 cifre: un Integer verrebbe mostrato come "2.009"
    build_year = fields.Char('Anno di costruzione', size=4)

    # --- Armatore e consegna ----------------------------------------------
    owner_id = fields.Many2one(
        'res.partner', 'Armatore', index=True, tracking=True)
    owner_since = fields.Date(
        'Armatore dal', compute='_compute_owner_since',
        inverse='_inverse_owner_since',
        help="Data da cui l'armatore attuale possiede la barca. "
             "Se vuota: data di consegna o data della modifica.")
    ownership_ids = fields.One2many(
        'boat.hull.ownership', 'hull_id', 'Storico proprietari')
    delivery_date = fields.Date('Data di consegna', tracking=True)
    warranty_end_date = fields.Date('Fine garanzia')
    home_port = fields.Char('Porto di stazionamento')

    state = fields.Selection([
        ('construction', 'In costruzione'),
        ('built', 'Costruita'),
        ('delivered', 'Consegnata'),
        ('retired', 'Dismessa'),
    ], string='Stato', default='construction', required=True, tracking=True)
    note = fields.Html('Note')

    # --- Relazioni ---------------------------------------------------------
    component_ids = fields.One2many(
        'boat.hull.component', 'hull_id', 'Componenti')
    repair_ids = fields.One2many('repair.order', 'boat_hull_id', 'Riparazioni')
    sale_order_ids = fields.One2many(
        'sale.order', 'boat_hull_id', 'Ordini di vendita')

    component_count = fields.Integer(compute='_compute_component_count')
    production_count = fields.Integer(compute='_compute_production_count')
    repair_count = fields.Integer(compute='_compute_repair_count')
    sale_count = fields.Integer(compute='_compute_sale_invoice_count')
    invoice_count = fields.Integer(compute='_compute_sale_invoice_count')

    _sql_constraints = [
        ('lot_uniq', 'unique(lot_id)',
         'Esiste già una scheda barca per questa matricola.'),
        ('hin_uniq', 'unique(hin, company_id)',
         "Questo HIN / CIN è già usato da un'altra barca."),
    ]

    # ----------------------------------------------------------------------
    # Compute
    # ----------------------------------------------------------------------
    @api.depends('lot_id.name', 'name')
    def _compute_display_name(self):
        for hull in self:
            label = hull.lot_id.name or ''
            if hull.name:
                label = '%s - %s' % (label, hull.name) if label else hull.name
            hull.display_name = label

    @api.depends('component_ids.state')
    def _compute_component_count(self):
        for hull in self:
            hull.component_count = len(hull.component_ids.filtered(
                lambda c: c.state == 'installed'))

    def _compute_production_count(self):
        for hull in self:
            hull.production_count = len(hull._get_productions())

    @api.depends('repair_ids')
    def _compute_repair_count(self):
        for hull in self:
            hull.repair_count = len(hull.repair_ids)

    @api.depends('sale_order_ids', 'repair_ids')
    def _compute_sale_invoice_count(self):
        for hull in self:
            hull.sale_count = len(hull.sale_order_ids)
            hull.invoice_count = len(hull._get_invoices())

    def _current_ownership(self):
        self.ensure_one()
        return self.ownership_ids.filtered(lambda l: not l.date_end)[:1]

    @api.depends('ownership_ids.date_start', 'ownership_ids.date_end')
    def _compute_owner_since(self):
        for hull in self:
            hull.owner_since = hull._current_ownership().date_start

    def _inverse_owner_since(self):
        # Gestito in create/write, dopo l'aggiornamento dello storico
        pass

    # ----------------------------------------------------------------------
    # Storico proprietari: aggiornato quando cambia l'armatore
    # ----------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        since_list = [fields.Date.to_date(vals.pop('owner_since', False) or None)
                      for vals in vals_list]
        hulls = super().create(vals_list)
        today = fields.Date.context_today(self)
        Ownership = self.env['boat.hull.ownership']
        for hull, since in zip(hulls, since_list):
            if hull.owner_id:
                Ownership.create({
                    'hull_id': hull.id,
                    'partner_id': hull.owner_id.id,
                    'date_start': since or hull.delivery_date or today,
                })
        return hulls

    def write(self, vals):
        since = None
        if 'owner_since' in vals:
            # Dal client la data arriva come testo 'AAAA-MM-GG': convertila
            since = fields.Date.to_date(vals.pop('owner_since') or None) or False
        old_owner = {hull.id: hull.owner_id for hull in self}
        res = super().write(vals)
        Ownership = self.env['boat.hull.ownership']
        today = fields.Date.context_today(self)
        for hull in self:
            current = hull._current_ownership()
            if 'owner_id' in vals and hull.owner_id != old_owner[hull.id]:
                change_date = since or today
                if current:
                    current.date_end = max(
                        change_date, current.date_start or change_date)
                if hull.owner_id:
                    Ownership.create({
                        'hull_id': hull.id,
                        'partner_id': hull.owner_id.id,
                        'date_start': change_date,
                    })
            elif since is not None and current:
                # Correzione della data: sposta anche la fine del precedente
                previous = hull.ownership_ids.filtered(
                    lambda l: l.date_end and current.date_start
                    and l.date_end == current.date_start)
                current.date_start = since
                if since:
                    previous.write({'date_end': since})
        return res

    # ----------------------------------------------------------------------
    # Vincoli e onchange
    # ----------------------------------------------------------------------
    @api.constrains('build_year')
    def _check_build_year(self):
        for hull in self:
            year = hull.build_year
            if year and not (len(year) == 4 and year.isdigit()
                             and 1900 <= int(year) <= 2100):
                raise ValidationError(_(
                    "L'anno di costruzione deve essere di 4 cifre, es. 2009."))

    @api.constrains('lot_id', 'product_id')
    def _check_lot_product(self):
        for hull in self:
            if hull.lot_id and hull.lot_id.product_id != hull.product_id:
                raise ValidationError(_(
                    "La matricola %(lot)s non appartiene al modello %(model)s.",
                    lot=hull.lot_id.name, model=hull.product_id.display_name))

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.lot_id and self.lot_id.product_id != self.product_id:
            self.lot_id = False

    # ----------------------------------------------------------------------
    # Helper
    # ----------------------------------------------------------------------
    def _get_productions(self):
        """Ordini di produzione che hanno prodotto questa matricola.

        Si passa dalle righe di movimento (e non solo da lot_producing_id)
        così funziona anche per gli ordini migrati da Odoo 12."""
        self.ensure_one()
        Production = self.env['mrp.production'].sudo()
        if not self.lot_id:
            return Production
        lines = self.env['stock.move.line'].sudo().search([
            ('lot_id', '=', self.lot_id.id),
            ('state', '=', 'done'),
            ('move_id.production_id', '!=', False),
        ])
        productions = lines.move_id.production_id
        productions |= Production.search([
            ('lot_producing_id', '=', self.lot_id.id),
            ('state', '=', 'done'),
        ])
        return productions

    def _get_invoices(self):
        self.ensure_one()
        orders = self.sale_order_ids | self.repair_ids.sale_order_id
        return orders.invoice_ids

    def _get_production_component_lines(self, production):
        """Righe di consumo (con matricola/lotto) relative a questo scafo."""
        self.ensure_one()
        return production.move_raw_ids.move_line_ids.filtered(
            lambda l: l.state == 'done' and l.lot_id)

    @api.model
    def _get_or_create_from_lot(self, lot):
        hull = self.with_context(active_test=False).search(
            [('lot_id', '=', lot.id)], limit=1)
        if not hull:
            hull = self.create({
                'product_id': lot.product_id.id,
                'lot_id': lot.id,
                'state': 'built',
                'build_year': str(fields.Date.context_today(self).year),
            })
        return hull

    # ----------------------------------------------------------------------
    # Azioni
    # ----------------------------------------------------------------------
    def action_sync_from_production(self):
        """Importa i componenti tracciati consumati negli ordini di
        produzione dello scafo. Le righe già importate vengono saltate."""
        Component = self.env['boat.hull.component']
        for hull in self:
            known = hull.component_ids.move_line_id
            created = Component
            productions = hull._get_productions()
            for production in productions:
                lines = hull._get_production_component_lines(production)
                for line in lines - known:
                    created |= Component.create({
                        'hull_id': hull.id,
                        'product_id': line.product_id.id,
                        'lot_id': line.lot_id.id,
                        'qty': line.quantity,
                        'install_date': fields.Date.context_today(
                            self, line.date),
                        'origin': 'production',
                        'production_id': production.id,
                        'move_line_id': line.id,
                    })
            if created:
                hull.message_post(body=_(
                    "%s componenti importati dalla produzione.", len(created)))
            if hull.state == 'construction' and productions:
                hull.state = 'built'
        return True

    def action_set_built(self):
        self.write({'state': 'built'})

    def action_set_delivered(self):
        today = fields.Date.context_today(self)
        for hull in self:
            hull.write({
                'state': 'delivered',
                'delivery_date': hull.delivery_date or today,
            })

    def action_set_retired(self):
        self.write({'state': 'retired'})

    def _action(self, xmlid):
        return self.env['ir.actions.act_window']._for_xml_id(xmlid)

    def action_view_components(self):
        self.ensure_one()
        action = self._action('boat_hull_card.action_boat_hull_component')
        action['domain'] = [('hull_id', '=', self.id)]
        action['context'] = {
            'default_hull_id': self.id,
            'search_default_installed': 1,
        }
        return action

    def action_view_productions(self):
        self.ensure_one()
        action = self._action('mrp.mrp_production_action')
        action['domain'] = [('id', 'in', self._get_productions().ids)]
        action['context'] = {}
        return action

    def action_view_repairs(self):
        self.ensure_one()
        action = self._action('repair.action_repair_order_tree')
        action['domain'] = [('boat_hull_id', '=', self.id)]
        action['context'] = {
            'default_boat_hull_id': self.id,
            'default_product_id': self.product_id.id,
            'default_lot_id': self.lot_id.id,
            'default_partner_id': self.owner_id.id,
        }
        return action

    def action_view_sale_orders(self):
        self.ensure_one()
        action = self._action('sale.action_orders')
        action['domain'] = [('boat_hull_id', '=', self.id)]
        action['context'] = {
            'default_boat_hull_id': self.id,
            'default_partner_id': self.owner_id.id,
        }
        return action

    def action_view_invoices(self):
        self.ensure_one()
        action = self._action('account.action_move_out_invoice_type')
        action['domain'] = [('id', 'in', self._get_invoices().ids)]
        action['context'] = {'default_move_type': 'out_invoice'}
        return action
