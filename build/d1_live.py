"""Dashboard 1 (Sheet EPI): ambil bagian data yang 'hidup' dari tab Export_* dan gabungkan
ke snapshot terenkripsi (d1_base.enc.json). Bagian lain dipertahankan dari snapshot."""
import base64, datetime, json, re, os

SHEET_ID = "1jTHW55eL54RDpUJO64cdnjBoDoglMMQ6PfZlnWX8cNY"
RANGES = {"Export_Risiko": "A1:Z300", "Export_Kinerja": "A1:Z400", "Mitigasi_Detail": "A1:T201",
          "Teks_Laporan": "A1:G404", "Exec_Summary": "A1:C20"}
RISK_TABS = ['1.EBITDA', '2.BOPO', '3.Kualitas', '4. ISP', '5. Blending', '678. Pasokan BB', '9. Beyond kWh', '10.COP', '11. ICOFR']
RANGES_B = {t: "A1:AO500" for t in RISK_TABS}                      # diambil FORMATTED (teks tabel apa adanya)
RANGES_C = {"DASHBOARD LMR": "A1:AQ120", "Data target": "A1:AX120", "Ambang Batas": "A1:AJ60",
            "Export_Komposit_Detail": "A1:Z60"}                           # diambil UNFORMATTED (angka mentah)
RANGES_A = {"A1": "A1:Z90", "A2": "A1:Z160", "A3": "A1:AR80", "A4": "A1:AB60"}
STR_RISK = {'Nama_Risiko', 'Sheet_Sumber', 'Periode', 'Bulan', 'Inheren_Level', 'Target_Residu_Level', 'Level_Risiko', 'Status_Data'}
STR_KIN = {'Indikator_ID', 'Indikator', 'Periode', 'Bulan', 'Status_Data'}
BLN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
ST_MAP = {"sudah dilaksanakan": "S", "sedang dilaksanakan": "SD", "belum dilaksanakan": "B", "s": "S", "sd": "SD", "b": "B"}

def _n(x):
    x = str(x).strip().replace('\u00a0', '')
    if x == '': return ''
    if x.endswith('%'):
        try: return float(x[:-1].replace(',', '.')) / 100
        except ValueError: return x
    try:
        f = float(x)
        return int(f) if re.fullmatch(r'-?\d+', x) else f
    except ValueError:
        return x

def _table(vals, strset):
    H = vals[0]; out = []
    for r in vals[1:]:
        if not r or not str(r[0]).strip(): continue
        r = (list(r) + [''] * len(H))[:len(H)]
        out.append({h: (str(v).strip() if h in strset else _n(v)) for h, v in zip(H, r)})
    return out

def parse(raw, raw_a=None, raw_b=None, raw_c=None):
    risiko = _table(raw['Export_Risiko'], STR_RISK)
    for d in risiko:
        for k in ('Risk_ID', 'Bulan_Ke', 'Triwulan'):
            d[k] = int(d[k])
    kin = _table(raw['Export_Kinerja'], STR_KIN)
    for d in kin:
        for k in ('Bulan_Ke', 'Triwulan'):
            d[k] = int(d[k])
    mit = []
    for r in raw['Mitigasi_Detail'][1:]:
        r = (list(r) + [''] * 20)[:20]
        if not re.fullmatch(r'\d+', str(r[0]).strip()): continue
        st = {}
        for m in range(12):
            v = str(r[7 + m]).strip()
            if v: st[str(m + 1)] = ST_MAP.get(v.lower(), v)
        mit.append({'id': int(r[0]), 'penyebab': r[1].strip(), 'mit': r[2].strip(), 'kontrol': r[3].strip(),
                    'eviden': r[4].strip(), 'timeline': r[5].strip(), 'pic': r[6].strip(), 'st': st,
                    'cat': '', 'upd': str(r[19]).strip()})
    teks = []
    for r in raw['Teks_Laporan'][1:]:
        r = (list(r) + [''] * 7)[:7]
        if not re.fullmatch(r'\d', str(r[0]).strip()) or not str(r[1]).strip() or not str(r[4]).strip(): continue
        teks.append({'tw': int(r[0]), 'b': r[1].strip(), 'id': int(r[2]) if str(r[2]).strip().isdigit() else None,
                     'n': int(r[3]) if str(r[3]).strip().isdigit() else 0, 't': r[4].strip(), 'v': r[5].strip(), 'k': r[6].strip()})
    ex = {}
    for r in raw['Exec_Summary'][1:]:
        if len(r) >= 3 and str(r[0]).strip().isdigit() and str(r[2]).strip(): ex[str(int(r[0]))] = r[2].strip()
    out = {'_b': raw_b, '_c': raw_c, 'risiko': risiko, 'kinerja': kin, 'mitdet': mit, 'teks': teks, 'execSummary': ex}
    if raw_a:
        import d1_atab
        a = d1_atab.parse(raw_a)
        # lindungi dari perubahan tata letak: pakai hanya bila hasilnya masuk akal
        if a['a1']['nilai'] and any(v is not None for v in a['a1']['nilai'].values()): out['a1'] = a['a1']
        if a['a2']['per'] and a['a2']['reg']: out['a2'] = a['a2']
        if a['a3']['rows'] and a['a3']['ang']: out['a3'] = a['a3']
        if a['a4']['params'] and a['a4']['m']: out['a4'] = a['a4']
    return out

def extras(D, raw_b, raw_c):
    """Bagian Dashboard 1 yang tadinya statis: detail per risiko, Data target, LMR, Ambang, Komposit.
    Tiap bagian hanya dipakai bila lolos pemeriksaan; jika tidak, snapshot dipertahankan."""
    import d1_detail, d1_misc
    notes = []
    amb = d1_misc.parse_ambang(raw_c.get('Ambang Batas', [])) if raw_c else None
    if amb and all(amb.values()):
        D['ambang'] = amb; D['ambangRpT'] = d1_misc.ambang_rpt(amb)
        D.setdefault('lmr', {})['ambangText'] = {k: v for k, v in D['ambangRpT'].items() if k != 'src'}
    else: notes.append('ambang')
    limit = D.get('ambang', {}).get('limit', 0) / 1e12 or None
    if raw_b and limit:
        det = d1_detail.parse(raw_b, limit)
        if len(det) == len(RISK_TABS) and sum(len(v['m']) for v in det.values()) >= 60:
            D['detail'] = det
        else: notes.append('detail')
    else: notes.append('detail')
    if raw_c and raw_c.get('Data target'):
        dt = d1_misc.parse_dtarget(raw_c['Data target'])
        if len(dt['res']) >= 9 and len(dt['inh']) >= 10: D['dtarget'] = dt
        else: notes.append('dtarget')
    if raw_c and raw_c.get('DASHBOARD LMR'):
        tw, inp, ews = d1_misc.parse_lmr(raw_c['DASHBOARD LMR'], D.get('lmr', {}))
        if len(tw) >= 9:
            D.setdefault('lmr', {})['tw'] = tw
            if len(inp) >= 9: D['lmr']['input'] = inp
            if ews.get('aman') and ews.get('waspada'): D['lmr']['ews'] = ews
        else: notes.append('lmr')
    if raw_c and raw_c.get('Export_Komposit_Detail'):
        k = d1_misc.parse_komposit(raw_c['Export_Komposit_Detail'], D.get('komposit', {}))
        if k and len(k['tw']) >= 3: D['komposit'] = k
        else: notes.append('komposit')
    if notes: print('Dashboard 1: bagian memakai snapshot ->', ', '.join(notes))

def tanggal():
    n = datetime.datetime.utcnow() + datetime.timedelta(hours=7)
    return "%d %s %d" % (n.day, BLN[n.month - 1], n.year)

def merge(base_html, live, pw_unused=None):
    """base_html: HTML terdekripsi snapshot; ganti objek DATA = {...}; dengan data yang digabung."""
    i = base_html.index('const DATA = ') + 13
    D, e = json.JSONDecoder().raw_decode(base_html[i:])
    if len(live['risiko']) < 100 or len(live['kinerja']) < 100: raise SystemExit('Dashboard 1: data tidak lengkap')
    for k, v in live.items():
        if k == 'execSummary':
            D[k] = {**D.get(k, {}), **v}      # ringkasan yang ditulis manual tidak hilang
        elif k == 'mitdet' and not v: continue
        elif k == 'teks' and not v: continue
        else: D[k] = v
    extras(D, live.get('_b'), live.get('_c'))
    D.pop('_b', None); D.pop('_c', None)
    D['generated'] = tanggal()
    blob = json.dumps(D, ensure_ascii=False, separators=(',', ':'))
    return base_html[:i] + blob + base_html[i + e:], blob
