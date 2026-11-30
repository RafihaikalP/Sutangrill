# SutanGrill - Proyek Akhir Visualisasi Data (DIF61143)
Dataset sintetis 3 cabang di Padang (Khatib Sulaiman, Limau Manis, Pondok), 1-31 Oktober 2026.

    pip install -r requirements.txt
    python src/generate_data.py   # -> data/raw (sengaja kotor, seed 61143)
    python src/clean_data.py      # -> data/clean + reports/cleaning_log.csv
    python src/baseline.py        # -> reports/baseline_kpi.json
    python src/brand.py           # -> reports/contrast_check.csv
    python -m streamlit run app/app.py   # dashboard interaktif (11 modul, 3 filter, 8 KPI, panel insight)
    python src/build_notebook.py  # (opsional) menyusun ulang notebook
    jupyter notebook notebooks/02_visualisasi_sutangrill.ipynb   # K1,K2,V1-V8,G1 -> reports/figures/

Tabel: branches, tables, areas, menu_cost, ingredients, orders, order_items, inventory, feedback.
Koordinat cabang dan asal pelanggan adalah koordinat pendekatan; data sepenuhnya sintetis.

Catatan: PNG untuk V6 dan G1 (Plotly) tidak dibuat otomatis tanpa kaleido dan Chrome; ambil screenshot dari notebook atau buka file HTML di reports/figures/.
Aset logo ada di assets/ (logo asli dari pengguna; micro_icon adalah usulan favicon).

Dashboard: app/app.py (antarmuka) dan app/core.py (data, KPI, aturan insight, grafik). Tema di .streamlit/config.toml.
reports/screenshots/ berisi tangkapan layar halaman penuh 11 modul dashboard (lebar 1500 px, 01_overview ... 11_about_data)
dan close-up tiga grafik jam lingkar (detail_*.png, resolusi 2x) untuk laporan.
reports/screenshots_preview/ berisi pratinjau versi tampilan lama (sebelum redesign), disimpan sebagai arsip.
