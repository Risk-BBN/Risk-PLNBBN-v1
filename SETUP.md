# Pembaruan otomatis dashboard dari Google Sheet

Dashboard 2 dibangun ulang oleh GitHub Actions (`.github/workflows/build.yml`) dari Google Sheet
**RISKPLNBBN Based on Kinerja Bulanan**. Data tetap terenkripsi (AES-256) di `index.html`;
tidak ada data mentah yang disimpan di repo.

Jadwal: tiap jam (cadangan), saat data Sheet berubah (lihat bawah), tombol manual (Actions -> "Bangun dashboard dari Google Sheet" -> Run workflow),
dan pemicu dari Apps Script. Jika data Sheet tidak berubah, tidak ada commit.

## Setup satu kali
1. **Akun layanan Google**: Google Cloud Console -> buat project -> aktifkan *Google Sheets API* ->
   IAM & Admin -> Service Accounts -> buat akun -> Keys -> Add key -> JSON (unduh).
2. **Bagikan kedua Sheet** (EPI dan Kinerja Bulanan) ke email akun layanan (`...@...iam.gserviceaccount.com`) dengan akses **Viewer**.
3. **GitHub Secrets** (Settings -> Secrets and variables -> Actions -> New repository secret):
   - `GOOGLE_SA_KEY` = seluruh isi file JSON dari langkah 1
   - `PW_D1` = sandi Dashboard 1
   - `PW_D2` = sandi Dashboard 2
4. Actions -> jalankan workflow sekali dengan **force** untuk uji.

## Update otomatis setiap data Sheet berubah (disarankan)
Skrip Apps Script memeriksa kedua Sheet secara berkala. Hanya kalau isi datanya berubah (termasuk
perubahan karena rumus, bukan hanya ketikan), skrip memanggil GitHub dan dashboard dibangun ulang.
Dari perubahan sampai tampil di dashboard sekitar 5-8 menit (maks. 5 menit menunggu pengecekan
+ build 30 dtk + deploy Pages 1-2 menit).

1. **Token GitHub**: github.com -> Settings -> Developer settings -> Fine-grained tokens -> Generate.
   Repository: hanya `Risk-BBN/Risk-PLNBBN-v1`. Permission: **Contents: Read and write**. Salin tokennya.
2. Buka salah satu Sheet -> Extensions -> Apps Script -> tempel kode di bawah -> simpan.
3. Project Settings (ikon roda gigi) -> Script Properties -> tambah `GH_TOKEN` = token tadi.
4. Jalankan fungsi `cekPerubahan` sekali (izinkan akses ke kedua Sheet).
5. Triggers (ikon jam) -> Add Trigger -> `cekPerubahan` -> Time-driven -> Minutes timer -> **Every 5 minutes**.
   (Setiap 1 menit juga bisa, tetapi akun Google gratis dibatasi total 90 menit eksekusi trigger per hari.)

```js
const REPO = 'Risk-BBN/Risk-PLNBBN-v1';
const SHEETS = {
  '1jTHW55eL54RDpUJO64cdnjBoDoglMMQ6PfZlnWX8cNY': ['Export_Risiko','Export_Kinerja','Mitigasi_Detail','Teks_Laporan','Exec_Summary','A1','A2','A3','A4','1.EBITDA','2.BOPO','3.Kualitas','4. ISP','5. Blending','678. Pasokan BB','9. Beyond kWh','10.COP','11. ICOFR','DASHBOARD LMR','Data target','Ambang Batas','Export_Komposit'],
  '1mqo6Wc1Awr1AAmS7GW44SqlCBuHhKEql-3-pDKMVtwA': ['HTML_Bulanan','HTML_KPI','HTML_EWS','HTML_Mitigasi','HTML_PetaRisiko','Pemantauan Mitigasi',
    '1.EBITDA','2.BOPO','3.Kualitas','4. ISP','5. Blending','678. Pasokan BB','9. Beyond kWh','10.COP','11. ICOFR']
};

function cekPerubahan() {
  const props = PropertiesService.getScriptProperties();
  const parts = [];
  Object.keys(SHEETS).forEach(id => {
    const ss = SpreadsheetApp.openById(id);
    SHEETS[id].forEach(nm => {
      const sh = ss.getSheetByName(nm);
      parts.push(nm + ':' + (sh ? JSON.stringify(sh.getDataRange().getValues()) : 'tidak-ada'));
    });
  });
  const raw = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, parts.join('|'));
  const hash = raw.map(b => ('0' + (b & 0xff).toString(16)).slice(-2)).join('');
  if (hash === props.getProperty('HASH')) return;            // tidak ada perubahan
  const res = UrlFetchApp.fetch('https://api.github.com/repos/' + REPO + '/dispatches', {
    method: 'post', contentType: 'application/json', muteHttpExceptions: true,
    headers: { Authorization: 'Bearer ' + props.getProperty('GH_TOKEN'), Accept: 'application/vnd.github+json' },
    payload: JSON.stringify({ event_type: 'sheet-updated' })
  });
  if (res.getResponseCode() === 204) props.setProperty('HASH', hash);   // simpan hanya jika berhasil
  else console.error('GitHub menolak: ' + res.getResponseCode() + ' ' + res.getContentText());
}
```

Jika sebuah tab belum ada, tulisan `tidak-ada` ikut di-hash dan tidak menyebabkan error.
Jadwal per jam di workflow tetap menjadi cadangan.

## Catatan
- Dashboard 1 sepenuhnya live: tab Export_*, A1-A4, sembilan sheet risiko (`build/d1_detail.py`), DASHBOARD LMR, Data target, Ambang Batas dan Export_Komposit (`build/d1_misc.py`). Hanya konfigurasi tetap (nama/bobot komposit, matriks) dan desain halaman dari snapshot terenkripsi `build/d1_base.enc.json` (jangan dihapus; build memerlukan `PW_D1` untuk membukanya). Bagian yang gagal pemeriksaan otomatis memakai snapshot.
- Mengubah tampilan Dashboard 2: edit `build/template_d2.html`, lalu jalankan workflow dengan *force*.
