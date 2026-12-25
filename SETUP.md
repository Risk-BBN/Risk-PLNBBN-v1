# Pembaruan otomatis dashboard dari Google Sheet

Dashboard 2 dibangun ulang oleh GitHub Actions (`.github/workflows/build.yml`) dari Google Sheet
**RISKPLNBBN Based on Kinerja Bulanan**. Data tetap terenkripsi (AES-256) di `index.html`;
tidak ada data mentah yang disimpan di repo.

Jadwal: tiap jam, tombol manual (Actions -> "Bangun dashboard dari Google Sheet" -> Run workflow),
dan pemicu dari Apps Script (opsional, lihat bawah). Jika data Sheet tidak berubah, tidak ada commit.

## Setup satu kali
1. **Akun layanan Google**: Google Cloud Console -> buat project -> aktifkan *Google Sheets API* ->
   IAM & Admin -> Service Accounts -> buat akun -> Keys -> Add key -> JSON (unduh).
2. **Bagikan kedua Sheet** (EPI dan Kinerja Bulanan) ke email akun layanan (`...@...iam.gserviceaccount.com`) dengan akses **Viewer**.
3. **GitHub Secrets** (Settings -> Secrets and variables -> Actions -> New repository secret):
   - `GOOGLE_SA_KEY` = seluruh isi file JSON dari langkah 1
   - `PW_D1` = sandi Dashboard 1
   - `PW_D2` = sandi Dashboard 2
4. Actions -> jalankan workflow sekali dengan **force** untuk uji.

## Opsional: update dalam hitungan menit setelah Sheet diedit
Buat Personal Access Token (fine-grained, repo ini, izin *Contents: Read and write*), lalu di Sheet:
Extensions -> Apps Script, tempel, simpan di Script Properties `GH_TOKEN`, dan buat trigger *On edit* (installable):

```js
function kePush() {
  const t = PropertiesService.getScriptProperties().getProperty('GH_TOKEN');
  const last = Number(PropertiesService.getScriptProperties().getProperty('LAST') || 0);
  if (Date.now() - last < 5 * 60 * 1000) return;          // maks. sekali per 5 menit
  PropertiesService.getScriptProperties().setProperty('LAST', String(Date.now()));
  UrlFetchApp.fetch('https://api.github.com/repos/Risk-BBN/risk-plnbbn-v1/dispatches', {
    method: 'post', contentType: 'application/json',
    headers: { Authorization: 'Bearer ' + t, Accept: 'application/vnd.github+json' },
    payload: JSON.stringify({ event_type: 'sheet-updated' })
  });
}
```

## Catatan
- Dashboard 1 live untuk tab Export_Risiko, Export_Kinerja, Mitigasi_Detail, Teks_Laporan, Exec_Summary dan A1-A4 (parser `build/d1_atab.py`). Bagian lain tetap dari snapshot terenkripsi `build/d1_base.enc.json` (jangan dihapus; build memerlukan `PW_D1` untuk membukanya).
- Mengubah tampilan Dashboard 2: edit `build/template_d2.html`, lalu jalankan workflow dengan *force*.
