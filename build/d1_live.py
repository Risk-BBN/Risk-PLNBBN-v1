"""Dashboard 1 (Sheet EPI): ambil bagian data yang 'hidup' dari tab Export_* dan gabungkan
ke snapshot terenkripsi (d1_base.enc.json). Bagian lain dipertahankan dari snapshot."""
import base64, datetime, json, re, os

SHEET_ID = "1jTHW55eL54RDpUJO64cdnjBoDoglMMQ6PfZlnWX8cNY"
RANGES = {"Export_Risiko": "A1:Z300", "Export_Kinerja": "A1:Z400", "Mitigasi_Detail": "A1:T201",
          "Teks_Laporan": "A1:G404", "Exec_Summary": "A1:C20"}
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

def parse(raw, raw_a=None):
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
    out = {'risiko': risiko, 'kinerja': kin, 'mitdet': mit, 'teks': teks, 'execSummary': ex}
    if raw_a:
        import d1_atab
        a = d1_atab.parse(raw_a)
        # lindungi dari perubahan tata letak: pakai hanya bila hasilnya masuk akal
        if a['a1']['nilai'] and any(v is not None for v in a['a1']['nilai'].values()): out['a1'] = a['a1']
        if a['a2']['per'] and a['a2']['reg']: out['a2'] = a['a2']
        if a['a3']['rows'] and a['a3']['ang']: out['a3'] = a['a3']
        if a['a4']['params'] and a['a4']['m']: out['a4'] = a['a4']
    return out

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
    D['generated'] = tanggal()
    blob = json.dumps(D, ensure_ascii=False, separators=(',', ':'))
    return base_html[:i] + blob + base_html[i + e:], blob
