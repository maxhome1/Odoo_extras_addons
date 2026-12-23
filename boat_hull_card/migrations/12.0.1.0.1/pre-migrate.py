# -*- coding: utf-8 -*-
"""Anno di costruzione: da intero a testo, conservando i valori esistenti."""


def migrate(cr, version):
    if not version:
        return
    cr.execute("""
        SELECT data_type FROM information_schema.columns
        WHERE table_name = 'boat_hull' AND column_name = 'build_year'
    """)
    row = cr.fetchone()
    if row and row[0] == 'integer':
        cr.execute("""
            ALTER TABLE boat_hull
            ALTER COLUMN build_year TYPE varchar(4)
            USING NULLIF(build_year, 0)::varchar
        """)
