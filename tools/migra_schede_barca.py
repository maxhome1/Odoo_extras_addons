"""
Copia i dati del modulo Scheda Barca da Odoo 12 a Odoo 18 via XML-RPC.

Cosa copia (in quest'ordine):
  1. modelli di barca (spunta "È un'imbarcazione") e compatibilità ricambi
  2. matricole di scafi e componenti (le crea in Odoo 18 se mancano)
  3. schede barca, con armatore attuale e data "Armatore dal"
  4. proprietari precedenti (storico)
  5. componenti installati
  6. campo Barca nei preventivi e ordini di vendita già presenti in Odoo 18

Passo 6: i preventivi NON vengono creati e cambia solo il campo Barca. Il
preventivo di Odoo 18 si riconosce dal numero (anche se scritto in "Documento
di origine" o "Riferimento cliente"), confermato da stesso cliente oppure da
stesso giorno e imponibile; altrimenti da cliente, giorno e imponibile insieme.
I casi dubbi vengono saltati e segnalati. Una barca già presente e diversa non
viene sovrascritta.

Come trova i record in Odoo 18:
  - prodotti: per codice interno, altrimenti per nome identico.
    I prodotti NON vengono creati: se mancano, lo script li elenca.
  - contatti: per ID esterno, partita IVA, email, nome identico.
    Se un armatore manca (es. privato), viene creato.
  - matricole: per nome + prodotto; se mancano vengono create.

Ogni record copiato riceve un ID esterno "__import__.v12_<modello>_<id>":
rilanciando lo script i record vengono aggiornati, non duplicati.

Uso:
    python migra_schede_barca.py          -> PROVA: legge e controlla, non scrive
    python migra_schede_barca.py --esegui -> copia davvero

    Con --solo-preventivi esegue soltanto il passo 6 (con o senza --esegui):
    python migra_schede_barca.py --solo-preventivi
    python migra_schede_barca.py --solo-preventivi --esegui

Prima di usarlo in produzione: provarlo sul database di prova e fare un
backup di Odoo 18. Odoo 12 viene solo letto.
"""
import getpass
import sys
import xmlrpc.client

# --- CONFIGURAZIONE ODOO 12 (solo lettura) ---
URL_V12 = 'http://indirizzo-odoo12:8069'
DB_V12 = 'nome_database_12'
USER_V12 = 'utente@esempio.it'

# --- CONFIGURAZIONE ODOO 18 (scrittura) ---
URL_V18 = 'http://indirizzo-odoo18:8069'
DB_V18 = 'nome_database_18'
USER_V18 = 'utente@esempio.it'

OPZIONI = {'--esegui', '--solo-preventivi'}
ESEGUI = '--esegui' in sys.argv
SOLO_PREVENTIVI = '--solo-preventivi' in sys.argv
PREFISSO = 'v12_'          # ID esterni: __import__.v12_boat_hull_15 ...
CTX = {'active_test': False, 'tz': 'Europe/Rome'}
CTX_PREVENTIVI = dict(CTX, tracking_disable=True)


class Odoo:
    def __init__(self, nome, url, db, user, pwd):
        self.nome, self.db, self.pwd = nome, db, pwd
        common = xmlrpc.client.ServerProxy('{}/xmlrpc/2/common'.format(url))
        self.uid = common.authenticate(db, user, pwd, {})
        if not self.uid:
            raise RuntimeError('{}: accesso non riuscito (utente o password)'.format(nome))
        self.models = xmlrpc.client.ServerProxy(
            '{}/xmlrpc/2/object'.format(url), allow_none=True)

    def call(self, model, method, *args, **kw):
        kw.setdefault('context', CTX)
        return self.models.execute_kw(self.db, self.uid, self.pwd, model,
                                      method, list(args), kw)

    def search_read(self, model, domain, fields, **kw):
        return self.call(model, 'search_read', domain, fields=fields, **kw)

    def has_model(self, model):
        return bool(self.call('ir.model', 'search', [('model', '=', model)]))


def m2o(value):
    """[id, nome] di XML-RPC -> id (o False)."""
    return value[0] if value else False


def pulito(value):
    return value if value not in (False, None) else False


def norma(testo):
    return ' '.join((testo or '').split()).lower()


def leggi_ordini(odoo, dominio, campi_extra):
    ordini = odoo.search_read('sale.order', dominio, [
        'name', 'partner_id', 'date_order', 'amount_untaxed',
        'boat_hull_id'] + campi_extra, order='id')
    ids = list({m2o(o['partner_id']) for o in ordini if o['partner_id']})
    contatti = {}
    if ids:
        for p in odoo.call('res.partner', 'read', ids, fields=['name', 'vat']):
            contatti[p['id']] = p
    for o in ordini:
        p = contatti.get(m2o(o['partner_id']), {})
        o['cliente'] = norma(p.get('name'))
        o['piva'] = norma(p.get('vat')).replace(' ', '')
        o['giorno'] = (o['date_order'] or '')[:10]
    return ordini


def stesso_cliente(a, b):
    if a['cliente'] and a['cliente'] == b['cliente']:
        return True
    return bool(a['piva'] and a['piva'] == b['piva'])


def stesso_giorno_importo(a, b):
    return bool(a['giorno'] and a['giorno'] == b['giorno']
                and abs(a['amount_untaxed'] - b['amount_untaxed']) < 0.01)


def trova_ordine(o12, ordini18):
    """Restituisce (ordine, None) oppure (None, motivo)."""
    numero = norma(o12['name'])
    per_numero = [o for o in ordini18 if norma(o['name']) == numero]
    per_riferimento = [o for o in ordini18 if numero in (
        norma(o['origin']), norma(o['client_order_ref']))]
    for gruppo in (per_numero, per_riferimento):
        ok = [o for o in gruppo
              if stesso_cliente(o12, o) or stesso_giorno_importo(o12, o)]
        if len(ok) == 1:
            return ok[0], None
        if len(ok) > 1:
            return None, '{} preventivi possibili in Odoo 18'.format(len(ok))
    ok = [o for o in ordini18
          if stesso_cliente(o12, o) and stesso_giorno_importo(o12, o)]
    if len(ok) == 1:
        return ok[0], None
    if len(ok) > 1:
        return None, '{} preventivi possibili in Odoo 18'.format(len(ok))
    if per_numero:
        return None, 'in Odoo 18 lo stesso numero ha cliente e importo diversi'
    return None, 'preventivo non trovato in Odoo 18'


def mappa_barche(v12, v18, ids_v12):
    """id barca Odoo 12 -> id barca Odoo 18."""
    esistenti = v18.search_read('boat.hull', [], ['lot_id'])
    ids_v18 = {b['id'] for b in esistenti}
    xmlid = {r['name']: r['res_id'] for r in v18.search_read('ir.model.data', [
        ('module', '=', '__import__'), ('model', '=', 'boat.hull')],
        ['name', 'res_id'])}
    mappa = {}
    for b in v12.call('boat.hull', 'read', ids_v12, fields=['lot_id']):
        trovata = xmlid.get('v12_boat_hull_{}'.format(b['id']))
        if trovata not in ids_v18:
            matricola = norma(b['lot_id'] and b['lot_id'][1])
            uguali = [x['id'] for x in esistenti if matricola and x['lot_id']
                      and norma(x['lot_id'][1]) == matricola]
            trovata = uguali[0] if len(uguali) == 1 else False
        mappa[b['id']] = trovata
    return mappa


class Migrazione:
    def __init__(self, v12, v18):
        self.v12, self.v18 = v12, v18
        self.prodotti = {}     # id prodotto v12 -> id v18
        self.contatti = {}     # id contatto v12 -> id v18
        self.matricole = {}    # id matricola v12 -> id v18
        self.barche = {}       # id barca v12 -> id v18
        self.modelli_ok = set()
        self.avvisi = []
        self.conteggi = {}
        self.lot_v12 = 'stock.production.lot'

    # ---------------------------------------------------------- utilità
    def avviso(self, testo):
        self.avvisi.append(testo)
        print('   [ATTENZIONE] ' + testo)

    def conta(self, chiave):
        self.conteggi[chiave] = self.conteggi.get(chiave, 0) + 1

    def xmlid_trova(self, nome):
        rows = self.v18.search_read('ir.model.data', [
            ('module', '=', '__import__'), ('name', '=', nome)],
            ['res_id', 'model'], limit=1)
        if not rows:
            return False
        res_id, model = rows[0]['res_id'], rows[0]['model']
        # il record potrebbe essere stato cancellato a mano
        if self.v18.call(model, 'search', [('id', '=', res_id)]):
            return res_id
        if ESEGUI:
            self.v18.call('ir.model.data', 'unlink', [rows[0]['id']])
        return False

    def xmlid_crea(self, nome, model, res_id):
        if ESEGUI:
            self.v18.call('ir.model.data', 'create', {
                'module': '__import__', 'name': nome,
                'model': model, 'res_id': res_id, 'noupdate': True})

    def scrivi(self, model, id_v12, vals, etichetta):
        """Crea o aggiorna in Odoo 18 il record corrispondente a id_v12."""
        nome_xmlid = '{}{}_{}'.format(PREFISSO, model.replace('.', '_'), id_v12)
        esistente = self.xmlid_trova(nome_xmlid)
        if esistente:
            if ESEGUI:
                self.v18.call(model, 'write', [esistente], vals)
            self.conta('record aggiornati: ' + etichetta)
            return esistente
        self.conta('record nuovi: ' + etichetta)
        if not ESEGUI:
            return -id_v12          # id fittizio in modalità prova
        nuovo = self.v18.call(model, 'create', vals)
        self.xmlid_crea(nome_xmlid, model, nuovo)
        return nuovo

    # ---------------------------------------------------------- corrispondenze
    def prodotto(self, id_v12):
        if not id_v12:
            return False
        if id_v12 in self.prodotti:
            return self.prodotti[id_v12]
        p = self.v12.search_read('product.product', [('id', '=', id_v12)],
                                 ['name', 'default_code'])[0]
        trovati = []
        if p['default_code']:
            trovati = self.v18.call('product.product', 'search',
                                    [('default_code', '=', p['default_code'])])
        if not trovati:
            trovati = self.v18.call('product.product', 'search',
                                    [('name', '=', p['name'])])
        if len(trovati) > 1:
            self.avviso('prodotto "{}": {} corrispondenze in Odoo 18, uso la prima'
                        .format(p['name'], len(trovati)))
        if not trovati:
            self.avviso('prodotto "{}" [{}] non trovato in Odoo 18: crealo e rilancia'
                        .format(p['name'], p['default_code'] or 'senza codice'))
        self.prodotti[id_v12] = trovati[0] if trovati else False
        return self.prodotti[id_v12]

    def contatto(self, id_v12):
        if not id_v12:
            return False
        if id_v12 in self.contatti:
            return self.contatti[id_v12]
        c = self.v12.search_read('res.partner', [('id', '=', id_v12)], [
            'name', 'vat', 'email', 'phone', 'mobile', 'street', 'street2',
            'city', 'zip', 'is_company'])[0]
        nome_xmlid = '{}res_partner_{}'.format(PREFISSO, id_v12)
        trovato = self.xmlid_trova(nome_xmlid)
        for campo in ('vat', 'email'):
            if not trovato and c[campo]:
                ids = self.v18.call('res.partner', 'search', [(campo, '=', c[campo])], limit=1)
                trovato = ids and ids[0]
        if not trovato:
            ids = self.v18.call('res.partner', 'search', [('name', '=', c['name'])], limit=1)
            trovato = ids and ids[0]
        if not trovato:
            self.conta('record nuovi: armatori')
            print('   [INFO] armatore "{}" non presente in Odoo 18: viene creato'.format(c['name']))
            if ESEGUI:
                vals = {k: pulito(c[k]) for k in (
                    'name', 'vat', 'email', 'phone', 'street', 'street2',
                    'city', 'zip', 'is_company')}
                if c.get('mobile') and not c.get('phone'):
                    vals['phone'] = c['mobile']
                trovato = self.v18.call('res.partner', 'create', vals)
                self.xmlid_crea(nome_xmlid, 'res.partner', trovato)
            else:
                trovato = -id_v12
        self.contatti[id_v12] = trovato
        return trovato

    def matricola(self, id_v12):
        if not id_v12:
            return False
        if id_v12 in self.matricole:
            return self.matricole[id_v12]
        lot = self.v12.search_read(self.lot_v12, [('id', '=', id_v12)],
                                   ['name', 'product_id'])[0]
        nome = (lot['name'] or '').strip()
        if nome != lot['name']:
            self.avviso('matricola "{}": tolti gli spazi iniziali/finali -> "{}"'
                        .format(lot['name'], nome))
        lot['name'] = nome
        prodotto = self.prodotto(m2o(lot['product_id']))
        trovato = False
        if prodotto:
            ids = self.v18.call('stock.lot', 'search', [
                ('name', '=', lot['name']), ('product_id', '=', prodotto)], limit=1)
            trovato = ids and ids[0]
            if not trovato:
                self.conta('record nuovi: matricole')
                if ESEGUI:
                    trovato = self.v18.call('stock.lot', 'create', {
                        'name': lot['name'], 'product_id': prodotto})
                else:
                    trovato = -id_v12
        else:
            self.avviso('matricola "{}" saltata: manca il prodotto'.format(lot['name']))
        self.matricole[id_v12] = trovato
        return trovato

    # ---------------------------------------------------------- passi
    def passo_modelli(self):
        print('\n[1/6] Modelli di barca e compatibilità ricambi')
        modelli = self.v12.search_read('product.template', [('is_boat', '=', True)], ['name'])
        for t in modelli:
            varianti = self.v12.call('product.product', 'search',
                                     [('product_tmpl_id', '=', t['id'])], limit=1)
            prod = self.prodotto(varianti and varianti[0])
            if prod:
                tmpl = self.v18.search_read('product.product', [('id', '=', prod)],
                                            ['product_tmpl_id'])[0]['product_tmpl_id'][0]
                if ESEGUI:
                    self.v18.call('product.template', 'write', [tmpl], {
                        'is_boat': True, 'is_storable': True, 'tracking': 'serial'})
                self.modelli_ok.add(tmpl)
                self.conta('modelli di barca')
                print('   [OK] {}'.format(t['name']))
        ricambi = self.v12.search_read('product.template',
                                       [('compatible_boat_tmpl_ids', '!=', False)],
                                       ['name', 'compatible_boat_tmpl_ids'])
        for r in ricambi:
            v18_ricambio = self.tmpl_v18(r['id'])
            v18_modelli = [x for x in (self.tmpl_v18(i) for i in r['compatible_boat_tmpl_ids']) if x]
            if v18_ricambio and v18_modelli:
                if ESEGUI:
                    self.v18.call('product.template', 'write', [v18_ricambio], {
                        'compatible_boat_tmpl_ids': [(4, i) for i in v18_modelli]})
                self.conta('ricambi con compatibilità')

    def segna_modello(self, prodotto_v18, nome):
        """Il modello di una scheda barca deve essere un'imbarcazione
        stoccabile con numero di serie, anche se in Odoo 12 mancava la spunta."""
        tmpl = self.v18.search_read('product.product', [('id', '=', prodotto_v18)],
                                    ['product_tmpl_id'])[0]['product_tmpl_id'][0]
        if tmpl in self.modelli_ok:
            return
        self.modelli_ok.add(tmpl)
        t = self.v18.search_read('product.template', [('id', '=', tmpl)],
                                 ['is_boat', 'is_storable', 'tracking'])[0]
        if not (t['is_boat'] and t['is_storable'] and t['tracking'] == 'serial'):
            print('   [INFO] "{}" impostato come modello di barca'.format(nome))
            self.conta('modelli di barca aggiunti')
            if ESEGUI:
                self.v18.call('product.template', 'write', [tmpl], {
                    'is_boat': True, 'is_storable': True, 'tracking': 'serial'})

    def tmpl_v18(self, tmpl_v12):
        varianti = self.v12.call('product.product', 'search',
                                 [('product_tmpl_id', '=', tmpl_v12)], limit=1)
        prod = self.prodotto(varianti and varianti[0])
        if not prod or prod < 0:
            return False
        return self.v18.search_read('product.product', [('id', '=', prod)],
                                    ['product_tmpl_id'])[0]['product_tmpl_id'][0]

    def passo_barche(self):
        print('\n[2/6] Matricole e  [3/6] Schede barca')
        campi = ['name', 'active', 'product_id', 'lot_id', 'hin', 'registration',
                 'build_year', 'owner_id', 'delivery_date', 'warranty_end_date',
                 'home_port', 'state', 'note']
        if self.v12_ha_storico:
            campi.append('owner_since')
        for h in self.v12.search_read('boat.hull', [], campi, order='id'):
            etichetta = h['lot_id'] and h['lot_id'][1] or h['name']
            prodotto = self.prodotto(m2o(h['product_id']))
            lot = self.matricola(m2o(h['lot_id']))
            if not prodotto or not lot:
                self.avviso('barca "{}" saltata: manca modello o matricola'.format(etichetta))
                continue
            self.segna_modello(prodotto, h['product_id'][1])
            anno = h['build_year']
            vals = {
                'name': pulito(h['name']),
                'active': h['active'],
                'product_id': prodotto,
                'lot_id': lot,
                'hin': pulito(h['hin']),
                'registration': pulito(h['registration']),
                'build_year': str(anno) if anno else False,
                'owner_id': self.contatto(m2o(h['owner_id'])),
                'delivery_date': pulito(h['delivery_date']),
                'warranty_end_date': pulito(h['warranty_end_date']),
                'home_port': pulito(h['home_port']),
                'state': h['state'],
                'note': pulito(h['note']),
            }
            if h['owner_id']:
                vals['owner_since'] = pulito(h.get('owner_since')) or pulito(h['delivery_date'])
            if not ESEGUI:
                vals = {k: v for k, v in vals.items() if not (isinstance(v, int) and v < 0)}
            self.barche[h['id']] = self.scrivi('boat.hull', h['id'], vals, 'barche')
            print('   [OK] {}'.format(etichetta))

    def passo_proprietari(self):
        print('\n[4/6] Proprietari precedenti')
        if not self.v12_ha_storico:
            print('   (Odoo 12 senza storico proprietari: nulla da copiare)')
            return
        # L'armatore attuale è già stato impostato sulla scheda barca:
        # qui si copiano solo i proprietari con data di fine.
        righe = self.v12.search_read('boat.hull.ownership', [('date_end', '!=', False)],
                                     ['hull_id', 'partner_id', 'date_start', 'date_end', 'note'])
        for r in righe:
            barca = self.barche.get(m2o(r['hull_id']))
            if not barca:
                continue
            vals = {
                'hull_id': barca,
                'partner_id': self.contatto(m2o(r['partner_id'])),
                'date_start': pulito(r['date_start']),
                'date_end': r['date_end'],
                'note': pulito(r['note']),
            }
            self.scrivi('boat.hull.ownership', r['id'], vals, 'proprietari precedenti')

    def passo_componenti(self):
        print('\n[5/6] Componenti installati')
        campi = ['hull_id', 'product_id', 'lot_id', 'qty', 'position', 'install_date',
                 'removal_date', 'state', 'origin', 'note']
        for c in self.v12.search_read('boat.hull.component', [], campi, order='id'):
            barca = self.barche.get(m2o(c['hull_id']))
            prodotto = self.prodotto(m2o(c['product_id']))
            if not barca or not prodotto:
                self.avviso('componente "{}" saltato: manca barca o prodotto'.format(
                    c['product_id'] and c['product_id'][1]))
                continue
            vals = {
                'hull_id': barca,
                'product_id': prodotto,
                'lot_id': self.matricola(m2o(c['lot_id'])),
                'qty': c['qty'],
                'position': pulito(c['position']),
                'install_date': pulito(c['install_date']),
                'removal_date': pulito(c['removal_date']),
                'state': c['state'],
                'origin': c['origin'],
                'note': pulito(c['note']),
            }
            self.scrivi('boat.hull.component', c['id'], vals, 'componenti')

    def passo_preventivi(self):
        print('\n[6/6] Campo Barca nei preventivi e ordini di vendita')
        ordini12 = leggi_ordini(self.v12, [('boat_hull_id', '!=', False)], [])
        ordini18 = leggi_ordini(self.v18, [], ['origin', 'client_order_ref'])
        print('   Odoo 12, con barca: {}   Odoo 18, totali: {}'.format(
            len(ordini12), len(ordini18)))
        if not ordini12:
            return
        barche = mappa_barche(self.v12, self.v18,
                              list({m2o(o['boat_hull_id']) for o in ordini12}))
        # Prima tutte le corrispondenze, così due preventivi di Odoo 12 non
        # possono finire sullo stesso preventivo di Odoo 18.
        coppie, usi = [], {}
        for o12 in ordini12:
            o18, motivo = trova_ordine(o12, ordini18)
            coppie.append((o12, o18, motivo))
            if o18:
                usi[o18['id']] = usi.get(o18['id'], 0) + 1
        for o12, o18, motivo in coppie:
            nome_barca = o12['boat_hull_id'][1]
            id_barca = m2o(o12['boat_hull_id'])
            barca = self.barche.get(id_barca) or barche.get(id_barca)
            if o18 and usi[o18['id']] > 1:
                motivo = '{} di Odoo 18 corrisponde a più preventivi di Odoo 12'.format(
                    o18['name'])
            elif o18 and not barca:
                motivo = 'barca non trovata in Odoo 18'
            elif o18 and o18['boat_hull_id'] and m2o(o18['boat_hull_id']) != barca:
                motivo = 'in Odoo 18 {} ha già la barca "{}", non la cambio'.format(
                    o18['name'], o18['boat_hull_id'][1])
            if motivo:
                self.avviso('{} ({}): {}'.format(o12['name'], nome_barca, motivo))
                self.conta('preventivi saltati')
                continue
            if o18['boat_hull_id']:
                self.conta('preventivi già compilati')
                continue
            if ESEGUI:
                self.v18.call('sale.order', 'write', [o18['id']],
                              {'boat_hull_id': barca}, context=CTX_PREVENTIVI)
            self.conta('preventivi compilati' if ESEGUI else 'preventivi da compilare')
            print('   [OK] {} -> {}: {}'.format(o12['name'], o18['name'], nome_barca))

    def esegui(self):
        if not self.v12.has_model('boat.hull'):
            raise RuntimeError('Odoo 12: modulo Scheda Barca non installato')
        if not self.v18.has_model('boat.hull'):
            raise RuntimeError('Odoo 18: installare prima il modulo Scheda Barca')
        self.v12_ha_storico = self.v12.has_model('boat.hull.ownership')
        if SOLO_PREVENTIVI:
            self.passo_preventivi()
            return
        self.passo_modelli()
        self.passo_barche()
        self.passo_proprietari()
        self.passo_componenti()
        self.passo_preventivi()


def main():
    sconosciute = [a for a in sys.argv[1:] if a not in OPZIONI]
    if sconosciute:
        print('[ERRORE] opzione non riconosciuta: ' + ' '.join(sconosciute))
        sys.exit(1)
    print('=' * 70)
    print('Scheda Barca: copia da Odoo 12 a Odoo 18')
    print('MODALITÀ: ' + ('ESECUZIONE (scrive in Odoo 18)' if ESEGUI
                          else 'PROVA (non scrive nulla; per copiare: --esegui)'))
    print('=' * 70)
    pwd12 = getpass.getpass('Password Odoo 12 ({}): '.format(USER_V12))
    pwd18 = getpass.getpass('Password Odoo 18 ({}, invio = stessa): '.format(USER_V18)) or pwd12
    try:
        v12 = Odoo('Odoo 12', URL_V12, DB_V12, USER_V12, pwd12)
        v18 = Odoo('Odoo 18', URL_V18, DB_V18, USER_V18, pwd18)
        print('[OK] Connesso a entrambe le istanze')
        mig = Migrazione(v12, v18)
        mig.esegui()
    except Exception as e:
        print('\n[ERRORE] {}'.format(e))
        sys.exit(1)

    print('\n' + '=' * 70)
    print('RIEPILOGO' + ('' if ESEGUI else ' (prova: nulla è stato scritto)'))
    for chiave in sorted(mig.conteggi):
        print('   {:<45} {}'.format(chiave, mig.conteggi[chiave]))
    if mig.avvisi:
        print('\n{} avvisi da controllare (vedi sopra).'.format(len(mig.avvisi)))
    else:
        print('\nNessun avviso.')


if __name__ == '__main__':
    main()
