"""Parser Data target, DASHBOARD LMR, Ambang Batas, Export_Komposit (Dashboard 1)."""
import re

def _g(r, i):
    return r[i] if i < len(r) and r[i] is not None else ''

def num(x):
    if isinstance(x, (int, float)): return x
    s = str(x).strip().replace('Rp', '').replace(',', '').replace('%', '').strip()
    if s in ('', '-', 'No Data'): return None
    try: return float(s)
    except ValueError: return None

def pct(x):
    if isinstance(x, (int, float)): return x
    v = num(x)
    return None if v is None else round(v / 100.0, 8)

def _int(x):
    v = num(x)
    return None if v is None else int(round(v))

# ---- Ambang Batas ----
def parse_ambang(raw):
    m = {}
    for row in raw:
        k = str(_g(row, 13)).strip()
        if k in ('Risk Capacity', 'Risk Appetite', 'Risk Tolerance', 'Risk Limit') and num(_g(row, 14)) is not None:
            m[k] = num(_g(row, 14))
    if len(m) < 4: return None
    return {'capacity': m['Risk Capacity'], 'appetite': m['Risk Appetite'], 'tolerance': m['Risk Tolerance'], 'limit': m['Risk Limit']}

def ambang_rpt(a):
    return {'limit': round(a['limit'] / 1e9), 'appetite': round(a['appetite'] / 1e9),
            'tolerance': round(a['tolerance'] / 1e9), 'capacity': round(a['capacity'] / 1e6), 'src': 'DASHBOARD LMR'}

# ---- Data target ----
def parse_dtarget(raw):
    res, inh = {}, []
    sect = 'res'
    for row in raw:
        a = str(_g(row, 0)).strip()
        if a.startswith('Risiko Inheren'): sect = 'inh'; continue
        if sect == 'res':
            no = str(_g(row, 4)).strip()
            if not re.fullmatch(r'\d+', no) or not str(_g(row, 5)).strip(): continue
            skD = [_int(_g(row, c)) for c in range(10, 14)]
            skP = [_int(_g(row, c)) for c in range(22, 26)]
            eks = [num(_g(row, c)) for c in range(30, 34)]
            sk = [_int(_g(row, c)) for c in range(34, 38)]
            lv = [str(_g(row, c)).strip() for c in range(42, 46)]
            res[str(int(no))] = {'nama': str(_g(row, 5)).strip(), 'skD': skD, 'skP': skP, 'eks': eks, 'sk': sk, 'lv': lv}
        else:
            if a not in ('Kuantitatif', 'Kualitatif'): continue
            no = str(_g(row, 1)).strip()
            inh.append({'jenis': a, 'no': int(no) if no.isdigit() else no, 'nama': str(_g(row, 2)).strip(),
                        'dampak': _dampak(_g(row, 3)), 'skD': _int(_g(row, 4)), 'prob': pct(_g(row, 5)),
                        'skP': _int(_g(row, 6)), 'eksp': num(_g(row, 7)), 'skala': _int(_g(row, 8)),
                        'level': str(_g(row, 9)).strip()})
    return {'res': res, 'inh': inh}

def _dampak(x):
    if isinstance(x, (int, float)): return x
    s = str(x).strip()
    if not s: return None
    m = re.fullmatch(r'([\d.,]+)\s*M', s)       # tampilan "235.4 M" (hanya jika tak ada nilai mentah)
    if m: return float(m.group(1).replace(',', '')) * 1e9
    return num(s)

# ---- DASHBOARD LMR ----
def parse_lmr(raw, base):
    """base = lmr snapshot (dipakai untuk struktur & fallback)."""
    tw, inp = {}, []
    ews = dict(base.get('ews', {}))
    for row in raw:
        if re.fullmatch(r'\d+', str(_g(row, 29)).strip()):
            v = [_int(_g(row, c)) for c in range(30, 34)]
            if all(x is not None for x in v): tw[str(int(num(_g(row, 29))))] = v
    names = [str(_g(r, 35)).strip() for r in raw[12:40] if str(_g(r, 35)).strip() and str(_g(r, 35)).strip() not in ('Risiko', 'Input Mitigasi per Risiko')]
    for i, r in enumerate(raw[12:40]):
        nm = str(_g(r, 35)).strip()
        if not nm or nm == 'Risiko' or nm.startswith('Input'): continue
        w = _g(r, 39)
        inp.append({'id': len(inp) + 1, 'risiko': nm, 'penyebab': str(_g(r, 36)).strip(), 'rencana': str(_g(r, 37)).strip(),
                    'pic': str(_g(r, 38)).strip(), 'waktu': (str(w).strip() or None)})
    for row in raw[10:20]:
        k = str(_g(row, 41)).strip()
        v = pct(_g(row, 42))
        if v is None: continue
        if k.startswith('AMAN'): ews['aman'] = v
        elif k.startswith('WASPADA'): ews['waspada'] = v
        elif k.startswith('BAHAYA'): ews['bahaya'] = v
    return tw, inp, ews

# ---- Komposit ----
def parse_komposit(raw_k, base):
    """raw_k = Export_Komposit (baris tabel panjang). Mengembalikan komposit dgn 'tw' diperbarui."""
    hdr = raw_k[0] if raw_k else []
    out = {}
    for row in raw_k[1:]:
        t = _int(_g(row, 1)); iid = str(_g(row, 3)).strip()
        if not t or not iid: continue
        ok = str(_g(row, 8)).strip() == 'Lengkap'
        out.setdefault(t, {})[iid] = (num(_g(row, 6)) if ok else None, num(_g(row, 7)) if ok else None)
    tws = []
    for t in sorted(out):
        d = out[t]
        a = [d.get('A%d' % i, (None, None)) for i in range(1, 5)]
        b = [d.get('B%d' % i, (None, None)) for i in range(1, 4)]
        sa = round(sum(x[1] for x in a), 6) if all(x[1] is not None for x in a) else None
        sb = round(sum(x[1] for x in b), 6) if all(x[1] is not None for x in b) else None
        tws.append({'tw': t, 'a': [x[0] for x in a], 'skorA': sa, 'b': [x[0] for x in b], 'skorB': sb})
    if not tws: return None
    k = dict(base); k['tw'] = tws
    return k
