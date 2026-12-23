{
    'name': 'Scheda Barca',
    'version': '18.0.1.0.0',
    'category': 'Manufacturing',
    'summary': "Scheda per scafo: componenti installati (as-built), "
               "ricambi, riparazioni, vendite e storico proprietari",
    'author': 'Cantieri Navali Casa',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'mail',        # chatter, tracking e attività sulla scheda barca
        'product',     # is_boat, compatibilità ricambi
        'uom',         # unità di misura dei componenti
        'stock',       # matricole (stock.lot), tracciabilità
        'mrp',         # ordini di produzione -> componenti as-built
        'repair',      # riparazioni / post-vendita
        'account',     # fatture collegate alla barca
        'sale',        # ordini di vendita ricambi
        'sale_stock',  # vendita ricambi con consegna da magazzino
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/boat_hull_component_views.xml',
        'views/boat_hull_ownership_views.xml',
        'views/boat_hull_views.xml',
        'views/res_partner_views.xml',
        'views/product_views.xml',
        'views/stock_lot_views.xml',
        'views/repair_views.xml',
        'views/sale_views.xml',
        'views/menus.xml',
    ],
    'installable': True,
    'application': True,
}
