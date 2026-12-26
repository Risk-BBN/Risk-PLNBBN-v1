# Panduan: dashboard otomatis diperbarui saat Google Sheet berubah

Hasil akhir: setiap data di Sheet **EPI** (Dashboard 1) atau **RISKPLNBBN Based on Kinerja Bulanan**
(Dashboard 2) berubah, dashboard di https://risk-bbn.github.io/Risk-PLNBBN-v1/ ikut berubah
paling lambat sekitar 20 menit kemudian. Data tetap terenkripsi dan login password tidak berubah.

Alur: Apps Script (cek tiap 15 menit) -> GitHub Actions (membaca Sheet lewat service account,
membangun `index.html` terenkripsi) -> GitHub Pages.

Waktu pengerjaan: sekitar 20-30 menit, hanya sekali.

---------------------------------------------------------------------------------------------

## BAGIAN A - Akun layanan Google (agar GitHub boleh membaca Sheet)

1. Buka https://console.cloud.google.com dengan akun Google yang memiliki kedua Sheet.
2. Klik pemilih project (kiri atas) -> **New project** -> nama: `dashboard-risiko` -> Create.
3. Menu kiri **APIs & Services** -> **Library** -> cari **Google Sheets API** -> **Enable**.
4. **IAM & Admin** -> **Service Accounts** -> **Create service account**.
   Nama: `dashboard-reader` -> Create and continue -> lewati peran (kosongkan) -> Done.
5. Klik akun layanan yang baru dibuat -> tab **Keys** -> **Add key** -> **Create new key** -> **JSON** -> Create.
   File `.json` terunduh. **Simpan, jangan dibagikan ke siapa pun dan jangan diunggah ke repo.**
6. Di halaman akun layanan, salin **emailnya** (bentuknya `dashboard-reader@dashboard-risiko.iam.gserviceaccount.com`).

## BAGIAN B - Bagikan kedua Sheet ke akun layanan

Untuk **kedua** Sheet (EPI dan RISKPLNBBN Based on Kinerja Bulanan):
1. Buka Sheet -> tombol **Share**.
2. Tempel email akun layanan dari langkah A6 -> peran **Viewer** -> hilangkan centang "Notify" -> Share.

## BAGIAN C - Secrets di GitHub

1. Buka https://github.com/Risk-BBN/Risk-PLNBBN-v1 -> **Settings** -> **Secrets and variables** -> **Actions**
   -> **New repository secret**. Buat tiga secret:

| Name | Value |
|---|---|
| `GOOGLE_SA_KEY` | buka file JSON dari A5 dengan Notepad, salin **seluruh isinya**, tempel |
| `PW_D1` | password login Dashboard 1 (persis sama dengan yang dipakai login) |
| `PW_D2` | password login Dashboard 2 (persis sama dengan yang dipakai login) |

   Hati-hati: salah ketik di `PW_D1`/`PW_D2` membuat dashboard terkunci dengan password lain.

## BAGIAN D - Uji build manual

1. Tab **Actions** -> workflow **Bangun dashboard dari Google Sheet** -> **Run workflow**
   -> centang **force** -> Run.
2. Tunggu ~1 menit. Hasil yang benar: tanda centang hijau, dan ada commit baru oleh `dashboard-bot`.
3. Jika merah, klik run -> job **build** -> langkah **Bangun index.html** -> baca pesannya (lihat bagian Masalah umum).
4. Buka dashboard, tekan **Ctrl+F5**, login dengan masing-masing password.

## BAGIAN E - Pemicu otomatis saat Sheet berubah

### E1. Token GitHub
1. GitHub -> foto profil -> **Settings** -> **Developer settings** -> **Personal access tokens** -> **Fine-grained tokens** -> **Generate new token**.
2. Name: `apps-script-dashboard`. Expiration: 1 tahun (catat tanggalnya di kalender).
3. Repository access: **Only select repositories** -> `Risk-BBN/Risk-PLNBBN-v1`.
4. Permissions -> Repository permissions -> **Contents: Read and write** -> Generate token. **Salin tokennya sekarang** (hanya muncul sekali).
   (Jika repo milik organisasi dan token ditolak, minta pemilik organisasi mengizinkan fine-grained token, atau gunakan akun pemilik repo.)

### E2. Apps Script
1. Buka salah satu Sheet -> **Extensions** -> **Apps Script**.
2. Hapus isi `Code.gs`, tempel kode berikut, lalu simpan (ikon disket):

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

3. Ikon roda gigi **Project Settings** -> **Script Properties** -> **Add script property**:
   Property `GH_TOKEN`, Value = token dari E1 -> Save.
4. Kembali ke editor, pilih fungsi `cekPerubahan` -> **Run** -> **Review permissions** -> pilih akun -> Advanced -> Go to ... -> Allow.
   (Peringatan "belum diverifikasi" normal untuk skrip milikmu sendiri.)
5. Ikon jam **Triggers** -> **Add Trigger**: fungsi `cekPerubahan`, event source **Time-driven**,
   type **Minutes timer**, **Every 15 minutes** -> Save.
   (Jangan 5 menit: sekali cek butuh sekitar 40 detik, sedangkan akun Gmail biasa hanya punya kuota trigger 90 menit per hari.)

## BAGIAN F - Uji dari ujung ke ujung
1. Ubah satu angka di Sheet (misal realisasi suatu KPI), tunggu paling lama sekitar 20 menit.
2. Tab Actions: harus ada run baru bertipe `repository_dispatch` berhasil hijau + commit baru.
3. Buka dashboard, **Ctrl+F5**, angka berubah. Kembalikan angka aslinya.

---------------------------------------------------------------------------------------------

## Yang ikut berubah otomatis
- **Dashboard 2**: seluruh tab HTML_* dan sembilan sheet risiko (peta, profil, tabel perhitungan, KPI, EWS).
- **Dashboard 1 (seluruhnya)**: Export_Risiko, Export_Kinerja, Mitigasi_Detail, Teks_Laporan, Exec_Summary, A1-A4,
  sembilan sheet risiko (tabel pertimbangan kemungkinan/dampak), DASHBOARD LMR, Data target, Ambang Batas dan
  Export_Komposit_Detail. Hanya teks/konfigurasi tetap (nama kriteria komposit, matriks, desain halaman) yang berasal
  dari snapshot `build/d1_base.enc.json`. Bila satu bagian gagal lolos pemeriksaan, bagian itu memakai snapshot
  dan pesan "bagian memakai snapshot" muncul di log build.

## Masalah umum
| Gejala | Penyebab | Solusi |
|---|---|---|
| Run merah di langkah "Bangun index.html" dalam < 10 detik | Secret belum ada / kosong | Periksa tiga secret di Bagian C |
| Pesan `403` atau `PERMISSION_DENIED` | Sheet belum dibagikan ke akun layanan | Ulangi Bagian B untuk kedua Sheet |
| Pesan `invalid_grant` / JSON error | `GOOGLE_SA_KEY` tidak utuh | Tempel ulang seluruh isi file JSON |
| `Sheets API has not been used` | API belum di-Enable | Bagian A3 |
| Login dashboard menolak password | `PW_D1`/`PW_D2` tidak sama dengan password login | Perbaiki secret, jalankan ulang dengan force |
| Apps Script: `GitHub menolak: 404` | Token tidak punya akses ke repo / nama repo salah | Buat ulang token (E1) |
| Apps Script: `401` | Token salah / kedaluwarsa | Perbarui `GH_TOKEN` |
| Data berubah tapi dashboard tidak | Cache browser | Ctrl+F5 / jendela Incognito |
| "Data tampak tidak lengkap" saat build | Sheet kosong sesaat / tab dihapus | Pastikan tab dan header tidak diubah namanya |

Jangan mengganti nama tab atau urutan kolom di Sheet tanpa memberi tahu, karena parser membacanya
berdasarkan nama tab dan judul kolom.

---------------------------------------------------------------------------------------------

## PROMPT untuk Claude (opsional - jika ingin dikerjakan lewat Claude in Chrome / browser)

Salin prompt di bawah ke Claude yang memiliki akses browser. Password dan isi file kunci diketik/ditempel
**oleh kamu sendiri**; Claude diminta berhenti pada langkah itu.

```
Bantu saya menyiapkan pembaruan otomatis dashboard dari Google Sheet. Kerjakan di browser,
satu langkah demi satu, dan jelaskan singkat apa yang kamu lakukan. Ikuti file PANDUAN-SETUP.md
di repo https://github.com/Risk-BBN/Risk-PLNBBN-v1 (Bagian A sampai F).

Aturan:
- JANGAN mengetik, menebak, atau menyalin password dashboard maupun isi file kunci JSON.
  Saat sampai di kolom nilai untuk GOOGLE_SA_KEY, PW_D1, PW_D2, GH_TOKEN, berhenti dan minta saya
  menempelkannya sendiri, lalu lanjut setelah saya bilang selesai.
- Jangan membagikan Sheet ke alamat selain email akun layanan yang kita buat bersama.
- Jangan mengubah isi data di Sheet, kecuali pada tes Bagian F dengan persetujuan saya, dan kembalikan seperti semula.
- Jangan menghapus resource apa pun di Google Cloud atau GitHub.
- Sebelum setiap klik yang mengubah pengaturan (Create key, Share, Add secret, Generate token, Add trigger), sebutkan dulu apa yang akan dilakukan.

Tujuan: Google Sheets API aktif, akun layanan dashboard-reader dibuat dan kedua Sheet
(EPI dan RISKPLNBBN Based on Kinerja Bulanan) dibagikan ke emailnya sebagai Viewer, tiga secret GitHub
terisi, run manual workflow "Bangun dashboard dari Google Sheet" (force) berhasil hijau, lalu Apps Script
cekPerubahan terpasang dengan trigger tiap 15 menit. Laporkan hasil tiap bagian dengan ringkas.
```
