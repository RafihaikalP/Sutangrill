# SutanGrill — Proyek Akhir Visualisasi Data (DIF61143)

Dasbor analitik operasional untuk **SutanGrill**, restoran fast-casual bergaya Modern Minang Steak & Rice Bowl
("Cita Rasa Minang, Sajian Cepat Modern") dengan tiga cabang di Kota Padang: Khatib Sulaiman, Limau Manis, dan Pondok.
Pengguna dasbor adalah manajer restoran dan kepala dapur.

Mata kuliah Visualisasi Data (DIF61143), Departemen Teknik Informatika, Universitas Andalas.

> **Data sintetis.** Seluruh data dibangkitkan dengan Python (seed 61143) untuk periode 1–31 Oktober 2026.
> Pola bisnis sengaja dirancang, sehingga temuan **tidak dapat digeneralisasi** ke restoran nyata.
> Koordinat cabang dan asal pelanggan bersifat pendekatan.

---

## Menjalankan proyek

Semua perintah dijalankan dari folder `sutangrill` (folder yang berisi README ini).

```powershell
python -m pip install -r requirements.txt
```

Bila pemasangan gagal karena paket `wordcloud` (belum tersedia untuk Python 3.15), pasang paket lainnya tanpa
`wordcloud`; dasbor tetap berjalan normal, hanya sel word cloud (K1) di notebook yang tidak dapat dijalankan:

```powershell
python -m pip install pandas numpy matplotlib seaborn plotly streamlit jupyter scipy
```

Jalankan dasbor:

```powershell
python -m streamlit run app/app.py
```

Dasbor terbuka di <http://localhost:8501>. Gunakan `python -m streamlit`, bukan `streamlit` saja, karena di Windows
perintah `streamlit` sering tidak ada di PATH.

### Membangun ulang data dan laporan pendukung (opsional)

Data bersih sudah tersedia di `data/clean/`, jadi langkah ini hanya perlu bila ingin membuat ulang dari awal.

| Perintah | Hasil |
|---|---|
| `python src/generate_data.py` | `data/raw/` — data mentah yang sengaja kotor (seed 61143) |
| `python src/clean_data.py` | `data/clean/` dan `reports/cleaning_log.csv` |
| `python src/baseline.py` | `reports/baseline_kpi.json` — nilai awal KPI |
| `python src/brand.py` | `reports/contrast_check.csv` — audit kontras warna |
| `python src/build_notebook.py` | menyusun ulang `notebooks/02_visualisasi_sutangrill.ipynb` |

Notebook dapat dibuka dan dijalankan dengan Jupyter; grafiknya disimpan ke `reports/figures/`.

---

## Isi dasbor

### Filter (berlaku untuk semua modul)
Rentang tanggal, cabang (pilih lebih dari satu), dan kategori menu, ditambah tombol **Unduh CSV** untuk data pesanan
sesuai filter. Kategori menu tidak memengaruhi okupansi dan pemborosan bahan.

### Delapan KPI dan targetnya

| KPI | Target |
|---|---|
| Total Revenue | dipantau |
| Total Orders | dipantau |
| Avg. Preparation Time | ≤ 10 menit |
| Delayed Orders (persiapan > 15 menit) | < 10% |
| Occupancy Rate | ≥ 25% |
| Profit Margin | ≥ 56% |
| Food Waste | ≤ 2,5% |
| Peringatan Aktif | 0 dari 4 aturan |

### Panel insight otomatis (4 aturan, dihitung ulang dari filter aktif)
- **Low Margin Alert** — ada menu bermargin kotor di bawah 25%.
- **Kitchen Delay Alert** — kombinasi cabang-jam (minimal 10 pesanan) dengan keterlambatan di atas 20%.
- **Low Stock Alert** — bahan di bawah level pesan ulang pada hari terakhir filter.
- **High Waste Alert** — bahan dengan pemborosan di atas 8%.

### Sebelas modul

| Kelompok | Modul | Isi utama |
|---|---|---|
| Menu | **Overview** | 8 kartu KPI, tren pendapatan harian per cabang, komposisi jenis pesanan, pendapatan per minggu per cabang, panel insight, menu prioritas tindakan, capaian lima target KPI, pendapatan per kategori, ringkasan cabang |
| Menu | **Alerts** | Semua peringatan beserta tabel jam rawan keterlambatan, bahan di bawah level pesan ulang, dan pemborosan per bahan |
| Operasional | **Orders** | Jam ramai pesanan (jam lingkar), jenis pesanan per cabang, rating tepat waktu vs terlambat, peta asal pelanggan |
| Operasional | **Kitchen** | Sebaran waktu persiapan, waktu persiapan per stasiun, jam rawan keterlambatan (jam lingkar), keterlambatan per cabang |
| Operasional | **Tables** | Okupansi meja per jam (jam lingkar), durasi duduk tamu, pemakaian meja |
| Biaya & Stok | **Inventory** | Pemborosan per bahan, kejadian stok habis, tingkat stok per bahan |
| Biaya & Stok | **Food Cost & Profit** | Margin per menu, harga vs margin, menu penyumbang laba, laba per kategori |
| Pelanggan & Cabang | **Customers** | Sebaran rating, rating menurut waktu persiapan, asal pelanggan teratas, metode pembayaran, ulasan yang sering muncul |
| Pelanggan & Cabang | **Branches** | Rapor cabang terhadap target, pesanan per hari dalam seminggu, profil jam ramai, nilai pesanan rata-rata, porsi pendapatan cabang |
| Lainnya | **Data & Export** | Ringkasan jumlah baris, pratinjau pesanan, unduh empat tabel terfilter, log pembersihan data |
| Lainnya | **About Data** | Definisi KPI dan target, aturan insight, cara membaca warna, keterbatasan data |

**Grafik jam lingkar** menggantikan heatmap untuk pola per jam: 12.00 di atas, searah jarum jam, satu batang per jam
operasional (10.00–21.00), dengan lingkaran putus-putus sebagai garis target dan ringkasan angka di tengah.

### Fitur tampilan
- **Mode gelap / terang** — tombol bulan/matahari di bilah atas atau menu ⚙ *Tampilan*. Semua kartu, grafik, dan kontrol
  ikut berganti; kontras teks pada mode gelap tetap ≥ 4,5:1.
- **Lonceng peringatan** — badge jumlah peringatan aktif; bila diklik menampilkan keempat aturan dengan tautan langsung
  ke modul terkait.
- **Kepadatan tampilan** — *Nyaman* (bawaan) atau *Ringkas* (jarak, kartu, dan tinggi grafik sekitar 20% lebih kecil).
- Pilihan tema dan kepadatan disimpan di alamat halaman, mis. `http://localhost:8501/?tema=gelap&kepadatan=ringkas`,
  sehingga tetap sama saat dimuat ulang atau dibagikan.
- Menu **⋮** di setiap kartu: keterangan grafik dan unduh data kartu (CSV).
- Grafik dapat dibuka layar penuh dan ditutup kembali.
- Animasi halus (maksimal 500 ms); semua animasi mati bila pengaturan sistem *prefers-reduced-motion* aktif.
- Format Indonesia: Rp659,8 juta, koma desimal, titik ribuan, nama hari dan bulan berbahasa Indonesia.

---

## Notebook visualisasi

`notebooks/02_visualisasi_sutangrill.ipynb` menjawab pertanyaan bisnis PB-01 sampai PB-12.

| Kode | Jenis | Visualisasi | Berkas di `reports/figures/` |
|---|---|---|---|
| K1 | Kualitatif | Word cloud ulasan pelanggan | `K1_wordcloud_ulasan.png` |
| K2 | Kualitatif | Diagram alur proses pesanan | `K2_alur_proses_pesanan.png` |
| V1 | Kuantitatif | Histogram dan KDE waktu persiapan | `V1_histogram_waktu_persiapan.png` |
| V2 | Kuantitatif | Box plot waktu persiapan per stasiun | `V2_boxplot_stasiun.png` |
| V3 | Kuantitatif | Jam lingkar keterlambatan per jam, per cabang | `V3_jam_lingkar_keterlambatan.png` |
| V4 | Kuantitatif | Bar chart margin per menu | `V4_bar_margin_menu.png` |
| V5 | Kuantitatif | Scatter harga vs margin | `V5_scatter_harga_margin.png` |
| V6 | Kuantitatif | Line chart pendapatan harian per cabang (Plotly) | `V6_line_pendapatan_harian.html` |
| V7 | Kuantitatif | Pemborosan dan stok tidak mencukupi | `V7_pemborosan_stok.png` |
| V8 | Kuantitatif | Jam lingkar okupansi meja per jam, per cabang | `V8_jam_lingkar_okupansi.png` |
| G1 | Geografis | Peta asal pelanggan (Plotly) | `G1_peta_asal_pelanggan.html` |

---

## Struktur folder

```
sutangrill/
├─ app/                 dasbor Streamlit
│  ├─ app.py            halaman, filter, sidebar, bilah atas, tata letak modul
│  ├─ core.py           data, filter, KPI, aturan insight, fungsi grafik (tanpa Streamlit)
│  └─ ui.py             CSS, tema terang/gelap, ikon, komponen HTML
├─ src/                 skrip data, audit warna, dan pembangun notebook
├─ data/
│  ├─ raw/              9 tabel mentah (sengaja kotor)
│  └─ clean/            9 tabel bersih: branches, tables, areas, menu_cost, ingredients,
│                       orders, order_items, inventory, feedback
├─ notebooks/           notebook visualisasi
├─ reports/
│  ├─ figures/          grafik notebook (K1, K2, V1–V8, G1)
│  ├─ screenshots/      tangkapan layar 11 modul (lebar 1500 px) + close-up 3 grafik jam lingkar
│  ├─ screenshots_preview/  arsip tampilan lama (sebelum redesign)
│  ├─ cleaning_log.csv, baseline_kpi.json, contrast_check.csv
│  └─ Laporan_Proyek_Akhir_SutanGrill_draft1.docx
├─ assets/              logo SutanGrill dan favicon
├─ .streamlit/config.toml   tema dan font (Fraunces, Plus Jakarta Sans)
└─ requirements.txt
```

---

## Catatan dan keterbatasan

- **Data sintetis, periode 31 hari, koordinat pendekatan.** Hubungan keterlambatan dan rating adalah asosiasi, bukan
  sebab-akibat.
- **Peta** (modul Orders, G1) memerlukan koneksi internet untuk memuat ubin peta.
- **Word cloud (K1):** paket `wordcloud` belum tersedia untuk Python 3.15 di Windows tanpa compiler C, sehingga sel K1
  tidak dapat dijalankan ulang di lingkungan tersebut. Gambar K1 yang ada dibuat dari data yang sama.
- **PNG untuk V6 dan G1** (Plotly) hanya dibuat bila `kaleido` dan Chrome tersedia; selain itu gunakan berkas HTML di
  `reports/figures/` atau tangkapan layar.
- **Belum tersedia:** ekspor dasbor ke satu berkas HTML mandiri dan `tests/run_checks.py` (prompt proyek bagian 7–8).
- Logo di `assets/` adalah logo asli SutanGrill; `micro_icon_1024.png` adalah usulan favicon.
