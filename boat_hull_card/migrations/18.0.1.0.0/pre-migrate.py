"""Scheda Barca: migrazione da Odoo 12 (12.0.1.0.x) a Odoo 18.

Eseguito PRIMA che Odoo carichi modelli e viste della nuova versione.
Non tocca i dati delle barche: prepara solo lo schema.
"""
import logging

_logger = logging.getLogger(__name__)


def _column_type(cr, table, column):
    cr.execute("""
        SELECT data_type FROM information_schema.columns
        WHERE table_name = %s AND column_name = %s
    """, (table, column))
    row = cr.fetchone()
    return row and row[0]


def migrate(cr, version):
    if not version:
        return
    _logger.info("Scheda Barca: pre-migrazione da %s", version)

    # 1. Viste del modulo scritte per Odoo 12 (tree, attrs, states,
    #    oe_chatter...): in Odoo 18 non sono più valide. Le elimino e Odoo
    #    le ricrea subito dai file della nuova versione.
    cr.execute("""
        SELECT res_id FROM ir_model_data
        WHERE module = 'boat_hull_card' AND model = 'ir.ui.view'
    """)
    view_ids = tuple(r[0] for r in cr.fetchall())
    if view_ids:
        cr.execute("DELETE FROM ir_ui_view WHERE id IN %s", (view_ids,))
        cr.execute("""
            DELETE FROM ir_model_data
            WHERE module = 'boat_hull_card' AND model = 'ir.ui.view'
        """)
        _logger.info("Scheda Barca: rimosse %s viste Odoo 12", len(view_ids))

    # 2. Anno di costruzione: nelle versioni 12.0.1.0.0 era un intero.
    if _column_type(cr, 'boat_hull', 'build_year') == 'integer':
        cr.execute("""
            ALTER TABLE boat_hull
            ALTER COLUMN build_year TYPE varchar(4)
            USING NULLIF(build_year, 0)::varchar
        """)
        _logger.info("Scheda Barca: anno di costruzione convertito in testo")
