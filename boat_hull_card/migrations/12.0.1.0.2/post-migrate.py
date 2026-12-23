# -*- coding: utf-8 -*-
"""Crea la riga dello storico proprietari per gli armatori già presenti."""
from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    Ownership = env['boat.hull.ownership']
    hulls = env['boat.hull'].with_context(active_test=False).search(
        [('owner_id', '!=', False)])
    for hull in hulls:
        if not hull.ownership_ids:
            Ownership.create({
                'hull_id': hull.id,
                'partner_id': hull.owner_id.id,
                'date_start': hull.delivery_date or hull.create_date.date(),
            })
