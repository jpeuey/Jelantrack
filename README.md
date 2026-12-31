# JelanTrack Jawa Tengah

Dashboard potensi minyak jelantah, harga, dan pemeriksaan setoran bank sampah di Jawa Tengah.

## Menjalankan di komputer

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows. Di Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Isi folder

| Berkas | Isi |
|---|---|
| `app.py` | Seluruh kode dashboard |
| `data/` | Data CSV dan batas peta |
| `.streamlit/config.toml` | Warna tema |
| `requirements.txt` | Pustaka yang dibutuhkan |

`data/contoh_setoran.csv` berisi angka simulasi, bukan data lapangan.
