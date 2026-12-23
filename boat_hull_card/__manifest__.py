# -*- coding: utf-8 -*-
{
    'name': 'Scheda Barca',
    'version': '12.0.1.0.2',
    'category': 'Manufacturing',
    'summary': "Scheda per scafo: componenti installati (as-built), "
               "ricambi, riparazioni e vendite collegati alla matricola",
    'description': """
Scheda Barca
============
Ogni imbarcazione prodotta (o da produrre) e' una matricola del prodotto
finito. La scheda raccoglie:

* dati scafo (HIN/CIN, anno, armatore, consegna, garanzia);
* componenti installati, importati in automatico dagli ordini di
  produzione e aggiornati dalle riparazioni (aggiunte / rimozioni);
* collegamenti a produzioni, riparazioni, ordini di vendita e fatture;
* compatibilita' dei ricambi con i modelli di barca.
""",
    'author': 'Cantieri Navali Casa',
    'license': 'LGPL-3',
    # Dipendenze esplicite (anche quelle già implicate da mrp/repair/sale_stock)
    'depends': [
        'base',
        'mail',                # chatter, tracking e attività sulla scheda barca
        'product',             # is_boat, compatibilità ricambi
        'uom',                 # unità di misura dei componenti
        'decimal_precision',   # precisione quantità componenti
        'stock',               # matricole (stock.production.lot), tracciabilità
        'mrp',                 # ordini di produzione -> componenti as-built
        'repair',              # riparazioni / post-vendita
        'account',             # fatture collegate alla barca
        'sale',                # ordini di vendita ricambi
        'sale_stock',          # vendita ricambi con consegna da magazzino
    ],
    # Nessuna libreria Python esterna richiesta
    'external_dependencies': {'python': [], 'bin': []},
    'data': [
        'security/ir.model.access.csv',
        'views/boat_hull_component_views.xml',
        'views/boat_hull_ownership_views.xml',
        'views/boat_hull_views.xml',
        'views/res_partner_views.xml',
        'views/product_views.xml',
        'views/stock_production_lot_views.xml',
        'views/repair_views.xml',
        'views/sale_views.xml',
        'views/menus.xml',
    ],
    'installable': True,
    'application': True,
}
