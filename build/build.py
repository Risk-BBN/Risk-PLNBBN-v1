#!/usr/bin/env python3
"""Bangun index.html terkunci (2 dashboard, 2 sandi).

Dashboard 1 : blob terenkripsi statis (build/d1.enc.json).
Dashboard 2 : dibaca dari Google Sheet (akun layanan), diurai, lalu dienkripsi ulang.

Env : GOOGLE_SA_KEY (JSON akun layanan), PW_D2 (sandi dashboard 2)
Opsi: --raw file.json (pakai data mentah lokal, tanpa Google), --force, --out path
"""
import argparse, base64, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHEET_ID = "1mqo6Wc1Awr1AAmS7GW44SqlCBuHhKEql-3-pDKMVtwA"
RISK_SHEETS = {'1.EBITDA':[1],'2.BOPO':[2],'3.Kualitas':[3],'4. ISP':[4],'5. Blending':[5],
               '678. Pasokan BB':[6,7,8],'9. Beyond kWh':[9],'10.COP':[10],'11. ICOFR':[11]}
RANGES = {'HTML_Bulanan':'A1:P400','HTML_KPI':'A1:L400','HTML_EWS':'A1:P60','HTML_Mitigasi':'A1:I60','HTML_PetaRisiko':'A1:K60','Pemantauan Mitigasi':'A1:FJ400'}
RANGES.update({k:'A1:AE600' for k in RISK_SHEETS})
MON = ['Januari','Februari','Maret','April','Mei','Juni','Juli','Agustus','September','Oktober','November','Desember']

def fetch(sheet_id=None, ranges=None, unformatted=False):
    sheet_id = sheet_id or SHEET_ID; ranges = ranges or RANGES
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    cred = service_account.Credentials.from_service_account_info(
        json.loads(os.environ['GOOGLE_SA_KEY']), scopes=['https://www.googleapis.com/auth/spreadsheets.readonly'])
    s = AuthorizedSession(cred)
    q = '&'.join('ranges=' + requests_quote("'%s'!%s" % (k, v)) for k, v in ranges.items())
    r = s.get('https://sheets.googleapis.com/v4/spreadsheets/%s/values:batchGet?%s' % (sheet_id, q + ('&valueRenderOption=UNFORMATTED_VALUE' if unformatted else '')))
    r.raise_for_status()
    raw = {}
    for vr in r.json()['valueRanges']:
        raw[vr['range'].split('!')[0].strip("'")] = vr.get('values', [])
    return raw

def requests_quote(x):
    from urllib.parse import quote
    return quote(x, safe='')

def pad(r, n): return (list(r) + [''] * n)[:n]
def num(x): return int(x) if str(x).strip().isdigit() else None
def g(r, j): return (r[j] if j < len(r) else '').strip()
def isnum(x): return bool(re.fullmatch(r'\d+', x))

def parse_main(raw):
    B = [pad(r, 16) for r in raw['HTML_Bulanan'][1:] if r and r[0]]
    K = [pad(r, 12) for r in raw['HTML_KPI'][1:] if r and r[0]]
    E = [pad(r, 16) for r in raw.get('HTML_EWS', [])[1:] if r and r[0]]
    M = [pad(r, 9) for r in raw.get('HTML_Mitigasi', [])[1:] if r and r[0]]
    P = [pad(r, 11) for r in raw.get('HTML_PetaRisiko', [])[1:] if r and r[0]]
    short = {int(r[1]): r[2] for r in P if r[1].isdigit()}
    risks, rows = {}, {}
    for r in B:
        m = int(r[0]); i = int(r[2])
        risks.setdefault(i, {'id': i, 'nama': r[3].strip(), 'short': short.get(i, str(i)), 'satuan': r[4]})
        rows.setdefault(m, {})[i] = {'tg': r[5], 're': r[6], 'pc': r[7], 'li': r[8], 'si': num(r[9]), 'lt': r[10],
                                     'st': num(r[11]), 'lr': r[12], 'sr': num(r[13]), 'ch': r[14]}
    KN = {'E': 'Hampir Pasti Terjadi', 'D': 'Sangat Mungkin Terjadi', 'C': 'Bisa Terjadi', 'B': 'Jarang Terjadi', 'A': 'Sangat Jarang Terjadi'}
    DN = ['Sangat Rendah', 'Rendah', 'Moderat', 'Tinggi', 'Sangat Tinggi']
    SC = {'E': [7,12,17,22,25], 'D': [4,9,14,19,24], 'C': [3,8,13,18,23], 'B': [2,6,11,16,21], 'A': [1,5,10,15,20]}
    def lv(s): return 'Low' if s <= 5 else 'Low to Moderate' if s <= 11 else 'Moderate' if s <= 15 else 'Moderate to High' if s <= 19 else 'High'
    skala = [{'s': sc, 'k': k, 'kn': KN[k], 'd': j + 1, 'dn': DN[j], 'lv': lv(sc)} for k, v in SC.items() for j, sc in enumerate(v)]
    kp = {}
    for r in K:
        k = kp.setdefault((r[0], r[2]), {'no': int(r[0]), 'ind': r[1], 'ukuran': r[2], 't26': r[3], 'sat': r[4], 'm': {}})
        k['m'][int(r[5])] = {'t': r[7], 'r': r[8], 'p': r[9]}
    ews = {'periode': E[0][0] if E else '', 'pembanding': E[0][1] if E else '',
           'rows': [{'no': int(r[2]), 'kpi': r[4], 'sat': r[5], 'tkm': r[6], 'tbi': r[7], 'rbi': r[8], 'pl': r[9], 'pi': r[10],
                     'tren': r[11], 'lv': r[12], 'sk': num(r[13]), 'st': r[14], 'rek': r[15]} for r in E]}
    mit = [{'no': int(r[0]), 'kpi': r[2], 'pc': r[3], 'st': r[4], 'penyebab': r[5], 'rencana': r[6], 'pic': r[7], 'waktu': r[8]}
           for r in M if r[0].isdigit()]
    return {'mon': MON, 'risks': [risks[i] for i in sorted(risks)],
            'rows': {str(m): {str(i): v for i, v in d.items()} for m, d in rows.items()},
            'skala': skala, 'kpi': list(kp.values()), 'ews': ews, 'mit': mit, 'pm': parse_pm(raw), 'pmx': parse_pmx(raw), 'src': 'RISKPLNBBN Based on Kinerja Bulanan'}

def parse_pm(raw):
    """Tab 'Pemantauan Mitigasi': per bulan, 11 blok risiko berdampingan (lebar 15 kolom)."""
    rows = raw.get('Pemantauan Mitigasi') or []
    g = lambda r, c: (str(rows[r][c]).strip() if r < len(rows) and c < len(rows[r]) and rows[r][c] is not None else '')
    heads = [i for i in range(len(rows)) if g(i, 1) in MON and g(i, 13) == '\u2191 Ringkasan']
    out = {}
    for hi, r0 in enumerate(heads):
        mo = MON.index(g(r0, 1)) + 1
        end = heads[hi + 1] if hi + 1 < len(heads) else len(rows)
        for k in range(11):
            b = 1 + 15 * k
            if g(r0, b) != g(r0, 1) or not g(r0, b + 2): continue
            d = r0 + 3
            stx = g(d, b + 12)
            st = 'BAHAYA' if 'BAHAYA' in stx.upper() else 'WASPADA' if 'WASPADA' in stx.upper() else 'AMAN' if 'AMAN' in stx.upper() else ''
            lv = lambda c: ' '.join(g(d, c).split())
            blk = {'inh': lv(b + 2), 'tgt': lv(b + 3), 'cur': lv(b + 4), 'chg': g(d, b + 5), 'kri': g(d, b + 6),
                   'pc': g(d, b + 10), 'st': st, 'items': []}
            cur = None
            for i in range(r0 + 6, end):
                pe, mi, ap, pm_ = g(i, b + 1), g(i, b + 2), g(i, b + 5), g(i, b + 10)
                if not (pe or mi or ap or pm_): continue
                if pe or cur is None:
                    cur = {'no': g(i, b), 'penyebab': pe, 'm': []}; blk['items'].append(cur)
                if mi or ap or pm_: cur['m'].append({'mitigasi': mi, 'action': ap, 'pantau': pm_})
            out.setdefault(str(mo), {})[str(k + 1)] = blk
    return out

def parse_pmx(raw):
    """Ringkasan status KRI per bulan (tabel No./Risiko/Januari..Desember) di tab Pemantauan Mitigasi."""
    rows = raw.get('Pemantauan Mitigasi') or []
    out = []
    for r in rows[:21]:
        r = list(r) + [''] * 15
        if str(r[1]).strip().isdigit() and str(r[2]).strip() and any(str(x).strip() for x in r[3:15]):
            def f(x):
                x = str(x)
                return 'AMAN' if '\U0001F7E2' in x else 'WASPADA' if '\U0001F7E1' in x else 'BAHAYA' if '\U0001F534' in x else ''
            out.append({'no': int(str(r[1]).strip()), 'nama': str(r[2]).strip(), 'm': [f(x) for x in r[3:15]]})
    return out

def parse_prof(raw):
    out = {}
    for sh, ids in RISK_SHEETS.items():
        rows = raw.get(sh, [])
        starts = [i for i, r in enumerate(rows) if g(r, 13) == 'Pertimbangan Tingkat Kemungkinan' and g(r, 1)]
        for bi, s in enumerate(starts):
            e = starts[bi + 1] if bi + 1 < len(starts) else len(rows)
            label = g(rows[s], 1)
            m = next((k + 1 for k, n in enumerate(MON) if label.startswith(n)), None)
            B = {'lbl': label, 'main': [], 'real': [], 'k': [], 'd': [], 'unit': '', 'crit': [],
                 'batas': g(rows[s + 1], 23) if s + 1 < len(rows) else '', 'kh': [], 'dh': [],
                 'critN': g(rows[s + 1], 24) if s + 1 < len(rows) else '',
                 'critH': [g(rows[s + 2], j) for j in range(23, 32)] if s + 2 < len(rows) else []}
            mode = None; stage = 0; rmode = False
            for i in range(s, e):
                r = rows[i]; c1 = g(r, 1)
                if c1 == 'Realisasi level risiko': rmode = True
                elif rmode:
                    if isnum(c1) and g(r, 2): B['real'].append([g(r, 2)] + [g(r, j) for j in range(3, 9)])
                elif i > s + 2 and isnum(c1) and g(r, 2):
                    row = [g(r, 2)] + [g(r, j) for j in range(3, 10)]
                    if not g(r, 3) and B['main']: row = [row[0]] + B['main'][0][1:]
                    B['main'].append(row)
                c13 = g(r, 13)
                if c13 == 'Pertimbangan Tingkat Kemungkinan': mode = 'k'; stage = 0
                elif c13 == 'Pertimbangan Tingkat Dampak': mode = 'd'; stage = 0
                elif c13.startswith('*'): B['unit'] = c13.lstrip('*').strip(); mode = None
                elif mode:
                    if c13 == 'Indikator': B[mode + 'h'] = [g(r, j) for j in range(13, 20)]; stage = 1
                    elif stage == 1 and g(r, 14) == 'a': B[mode + 'h2'] = [g(r, j) for j in range(14, 20)]; stage = 2
                    elif stage == 2 and c13: B[mode].append([g(r, j) for j in range(13, 20)])
                if isnum(g(r, 23)) and g(r, 24) and g(r, 25): B['crit'].append([g(r, j).replace('\n', ' ') for j in range(23, 32)])
            for rid in ids: out.setdefault(rid, {})[m] = B
    return {str(k): {str(m): v for m, v in d.items()} for k, d in out.items()}

def parse_hdr(raw):
    out = {}
    for sh, ids in RISK_SHEETS.items():
        rows = raw.get(sh, [])[:12]; h = {}
        for r in rows:
            k = g(r, 1).rstrip(':').strip().lower(); v = (r[3] if len(r) > 3 else '').strip()
            if k == 'id risiko': h['id'] = v
            elif k == 'deskripsi risiko': h['desk'] = v
            elif k == 'sasaran kinerja': h['sasaran'] = v
        for rid in ids:
            d = h.get('desk', '')
            if len(ids) > 1:
                ln = [x.strip() for x in d.split('\n') if x.strip()]
                m = next((x for x in ln if re.match(r'%d\s*\.' % rid, x)), None)
                if m: d = re.sub(r'^\d+\s*\.\s*', '', m)
            out[str(rid)] = {'id': str(rid), 'desk': d, 'sasaran': h.get('sasaran', '')}
    return out

def decrypt(E, pw):
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    b = base64.b64decode
    key = PBKDF2HMAC(hashes.SHA256(), 32, b(E['salt']), E['iter']).derive(pw.encode())
    return AESGCM(key).decrypt(b(E['iv']), b(E['ct']), None).decode()

def encrypt(html, pw, it=600000):
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(hashes.SHA256(), 32, salt, it).derive(pw.encode())
    ct = AESGCM(key).encrypt(iv, html.encode(), None)
    b = lambda x: base64.b64encode(x).decode()
    return {'v': 1, 'iter': it, 'salt': b(salt), 'iv': b(iv), 'ct': b(ct)}

LOGIN_JS = open(os.path.join(HERE, 'login_tail.js')).read()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw'); ap.add_argument('--force', action='store_true'); ap.add_argument('--out', default=os.path.join(ROOT, 'index.html'))
    ap.add_argument('--dump-raw'); ap.add_argument('--raw1'); ap.add_argument('--raw1A'); ap.add_argument('--raw1B'); ap.add_argument('--raw1C')
    a = ap.parse_args()
    raw = json.load(open(a.raw)) if a.raw else fetch()
    if a.dump_raw: json.dump(raw, open(a.dump_raw, 'w'), ensure_ascii=False)
    data = parse_main(raw); data['prof'] = parse_prof(raw); data['hdr'] = parse_hdr(raw)
    n_rows = sum(len(v) for v in data['rows'].values())
    if n_rows < 50 or len(data['prof']) < 11: sys.exit('Data tidak lengkap (rows=%d, prof=%d); build dibatalkan' % (n_rows, len(data['prof'])))
    blob = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    # ---- Dashboard 1 ----
    import d1_live
    pw1 = os.environ.get('PW_D1')
    d1_html = d1_blob = None; live = {}
    if pw1:
        raw1 = json.load(open(a.raw1)) if a.raw1 else fetch(d1_live.SHEET_ID, d1_live.RANGES)
        rawA = (json.load(open(a.raw1A)) if a.raw1A else fetch(d1_live.SHEET_ID, d1_live.RANGES_A, True)) if (a.raw1A or not a.raw1) else None
        rawB = json.load(open(a.raw1B)) if a.raw1B else (None if a.raw1 else fetch(d1_live.SHEET_ID, d1_live.RANGES_B))
        rawC = json.load(open(a.raw1C)) if a.raw1C else (None if a.raw1 else fetch(d1_live.SHEET_ID, d1_live.RANGES_C, True))
        live = d1_live.parse(raw1, rawA, rawB, rawC)
        base = decrypt(json.load(open(os.path.join(HERE, 'd1_base.enc.json'))), pw1)
        d1_html, d1_blob = d1_live.merge(base, live)
    digest = hashlib.sha256((blob + json.dumps(live, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
    hp = os.path.join(HERE, 'data.sha256')
    if not a.force and os.path.exists(hp) and open(hp).read().strip() == digest and os.path.exists(a.out):
        print('Data tidak berubah; tidak ada yang dibangun.'); return
    tpl = open(os.path.join(HERE, 'template_d2.html')).read()
    assert tpl.count('/*__DATA__*/null') == 1
    d2 = tpl.replace('/*__DATA__*/null', blob)
    pw = os.environ['PW_D2']
    E = [encrypt(d1_html, pw1) if d1_html else json.load(open(os.path.join(HERE, 'd1_base.enc.json'))), encrypt(d2, pw)]
    head = open(os.path.join(HERE, 'login_head.html')).read()
    open(a.out, 'w').write(head + '<script>\nconst ENC = ' + json.dumps(E, separators=(',', ':')) + ';\n' + LOGIN_JS)
    open(hp, 'w').write(digest + '\n')
    print('index.html dibangun (%d baris data, hash %s)' % (n_rows, digest[:12]))

if __name__ == '__main__':
    main()
