"""Parser tab A1-A4 (indikator KPMR) Sheet EPI -> kunci a1..a4 pada DATA Dashboard 1.
Dibaca per label/judul blok, bukan nomor baris tetap."""
import re

BLN = ["januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus", "september", "oktober", "november", "desember"]

def mon(s):
    s = str(s).strip().lower().replace('\u00a0', ' ')
    for i, b in enumerate(BLN):
        if s.startswith(b[:5]) or s.startswith(b): return i + 1
    return None

def num(x):
    if x is None: return None
    if isinstance(x, (int, float)): return x
    s = str(x).strip().replace('\u00a0', '')
    if s == '' or s in ('-', '–'): return None
    pct = s.endswith('%')
    s2 = s.rstrip('%').replace(',', '') if re.search(r'\d,\d{3}', s) else s.rstrip('%').replace(',', '.')
    try: f = float(s2)
    except ValueError: return None
    if pct: f /= 100
    return int(f) if f == int(f) and abs(f) < 1e15 else f

def g(r, j): return r[j] if j < len(r) else ''
def txt(r, j): return str(g(r, j)).replace('\u00a0', ' ').strip()

def headers(rows, c1='No', c2=None):
    return [i for i, r in enumerate(rows) if txt(r, 1) == c1 and (c2 is None or txt(r, 2) == c2)]

def month_cols(r, first, step_limit=40):
    out = {}
    for j in range(first, min(len(r), step_limit)):
        m = mon(g(r, j))
        if m and str(g(r, j)).strip(): out[m] = j
    return out

def a1(rows):
    nilai = {m: None for m in range(1, 13)}
    for h in headers(rows, 'No', 'Risiko'):
        cols = month_cols(rows[h], 3)
        for i in range(h + 1, min(h + 20, len(rows))):
            if txt(rows[i], 1) == 'Skala Penilaian':
                for m, j in cols.items(): nilai[m] = num(g(rows[i], j))
                break
    return {'nilai': {str(m): v for m, v in nilai.items()}}

def a2(rows):
    per, nilai = {}, {m: None for m in range(1, 13)}
    for h in headers(rows, 'No', 'Risiko'):
        cols = month_cols(rows[h], 3)
        i = h + 2
        while i < len(rows) and txt(rows[i], 1) != 'Total':
            r = rows[i]
            if re.fullmatch(r'\d+', txt(r, 1)):
                rid = int(txt(r, 1))
                for m, j in cols.items():
                    t, rr, p = num(g(r, j)), num(g(r, j + 1)), num(g(r, j + 2))
                    if t is not None or rr is not None: per.setdefault(str(rid), {})[str(m)] = {'t': t, 'r': rr, 'p': p}
            i += 1
        for k in range(i, min(i + 5, len(rows))):
            if txt(rows[k], 1) == 'Nilai':
                for m, j in cols.items(): nilai[m] = num(g(rows[k], j))
                break
    reg = []
    start = next((i for i, r in enumerate(rows) if txt(r, 1).startswith('Daftar Mitigasi')), None)
    if start is not None:
        rid = None
        for r in rows[start + 2:]:
            if txt(r, 1).startswith('Keterangan'): break
            if re.fullmatch(r'\d+', txt(r, 1)): rid = int(txt(r, 1))
            mit = txt(r, 3)
            if rid is None or not mit: continue
            reg.append({'id': rid, 'mit': mit, 'pic': txt(r, 7), 'waktu': txt(r, 9), 'status': txt(r, 10), 'prog': num(g(r, 11))})
    return {'per': per, 'nilai': {str(m): v for m, v in nilai.items()}, 'reg': reg}

def a3(rows):
    h = next((i for i, r in enumerate(rows) if txt(r, 1) == 'No' and txt(r, 4) == 'Mitigasi'), None)
    out = {'ang': {}, 'nilai': {}, 'rows': []}
    if h is None: return out
    cols = {}
    for j in range(5, len(rows[h])):
        m = mon(g(rows[h], j))
        if m and str(g(rows[h], j)).strip(): cols[m] = j
    rid = None
    for r in rows[h + 2:]:
        c1 = txt(r, 1)
        if c1 == 'Total':
            for m, j in cols.items(): out['ang'][str(m)] = {'t': num(g(r, j)), 'r': num(g(r, j + 1))}
        elif c1 == 'Skala Penilaian':
            for m, j in cols.items(): out['nilai'][str(m)] = num(g(r, j))
            break
        else:
            if re.fullmatch(r'\d+', c1): rid = int(c1)
            if rid is None or not txt(r, 4): continue
            no = num(g(r, 3))
            out['rows'].append({'rid': rid, 'no': no, 'mit': txt(r, 4),
                                'v': {str(m): [num(g(r, j)), num(g(r, j + 1))] for m, j in cols.items()}})
    return out

def a4(rows):
    params, m_out = [], {}
    for h in headers(rows, 'No', 'Parameter'):
        cols = {}
        for j in range(4, len(rows[h])):
            m = mon(g(rows[h], j))
            if m and str(g(rows[h], j)).strip(): cols[m] = j
        i = h + 2; vals = {m: [] for m in cols}; first = not params
        while i < len(rows) and txt(rows[i], 1) != 'SKOR A4':
            r = rows[i]
            if txt(r, 2):
                if first: params.append([txt(r, 2), num(g(r, 3))])
                for m, j in cols.items(): vals[m].append(num(g(r, j)))
            i += 1
        for m, j in cols.items():
            m_out[str(m)] = {'v': vals[m], 'skor': num(g(rows[i], j)) if i < len(rows) else None}
    return {'params': params, 'm': m_out}

def parse(raw):
    return {'a1': a1(raw['A1']), 'a2': a2(raw['A2']), 'a3': a3(raw['A3']), 'a4': a4(raw['A4'])}
