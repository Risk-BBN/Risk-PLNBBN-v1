"""Parser sheet detail per risiko (Dashboard 1) -> DATA['detail'][sheet]['m'][bulan]."""
import re

SHEETS = ['1.EBITDA', '2.BOPO', '3.Kualitas', '4. ISP', '5. Blending', '678. Pasokan BB', '9. Beyond kWh', '10.COP', '11. ICOFR']
COL = 13  # kolom N: tabel pertimbangan
BLN = ['januari', 'februari', 'maret', 'april', 'mei', 'juni', 'juli', 'agustus', 'september', 'oktober', 'november', 'desember']

def _g(r, i):
    return r[i] if i < len(r) and r[i] is not None else ''

def _table(raw, i):
    """i = baris judul tabel. Mengembalikan dict title/head/formula/rows."""
    title = _g(raw[i], COL).strip()
    head = []
    for c in range(COL, COL + 20):
        v = _g(raw[i + 1], c).strip() if i + 1 < len(raw) else ''
        if v == '': break
        head.append(v)
    n = len(head)
    frow = raw[i + 2] if i + 2 < len(raw) else []
    formula = [str(_g(frow, COL + c)).strip() for c in range(n)]
    rows = []
    j = i + 3
    while j < len(raw) and str(_g(raw[j], COL)).strip() != '' and not str(_g(raw[j], COL)).startswith('Pertimbangan tingkat') and str(_g(raw[j], COL)) != 'Bulan ke-':
        rows.append([str(_g(raw[j], COL + c)).strip() for c in range(n)])
        j += 1
    return {'title': title, 'head': head, 'formula': formula, 'rows': rows}

def parse_sheet(raw):
    out = {}
    starts = [i for i, r in enumerate(raw) if str(_g(r, COL)).startswith('Pertimbangan tingkat kemungkinan')]
    for si, i in enumerate(starts):
        # nomor bulan: baris 'Bulan ke-' sebelum judul
        mo = None
        first = str(_g(raw[i], 0)).strip().split(' ')[0].lower()
        if first in BLN: mo = BLN.index(first) + 1
        if mo is None:  # cadangan: baris 'Bulan ke-' sebelum judul
            for b in range(i - 1, max(i - 4, -1), -1):
                if str(_g(raw[b], COL)).strip() == 'Bulan ke-':
                    try: mo = int(float(_g(raw[b], COL + 1)))
                    except ValueError: pass
                    break
        if mo is None: continue
        end = starts[si + 1] if si + 1 < len(starts) else len(raw)
        end = min(end, i + 40)
        d_i = next((j for j in range(i, end) if str(_g(raw[j], COL)).startswith('Pertimbangan tingkat dampak')), None)
        tbl = {'k': _table(raw, i)}
        tbl['d'] = _table(raw, d_i) if d_i is not None else {'title': '', 'head': [], 'formula': [], 'rows': []}
        pk = pd = ''
        for j in range(i, end):
            a = str(_g(raw[j], 0)).strip()
            if a == 'Pertimbangan Kemungkinan': pk = str(_g(raw[j], 2))
            elif a == 'Pertimbangan Dampak': pd = str(_g(raw[j], 2))
        kosong = not pk and not pd and all(not any(c for c in r[1:]) for t in tbl.values() for r in t['rows'])
        if kosong: continue   # bulan belum terisi sama sekali
        out[str(mo)] = {'lines': [], 'notes': [], 'pk': pk, 'pd': pd, 'tbl': tbl}
    return out

def parse(raw, limit):
    det = {}
    for sh in SHEETS:
        if sh not in raw or not raw[sh]: continue
        m = parse_sheet(raw[sh])
        if m: det[sh] = {'limit': limit, 'm': m}
    return det
