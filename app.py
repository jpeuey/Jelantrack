"""Dashboard JelanTrack Jawa Tengah.

Jalankan dengan:  streamlit run app.py
Isi berkas: 1) pengaturan, 2) data dan perhitungan, 3) gaya tampilan, 4) tab demi tab.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale
import streamlit as st

# ------------------------------------------------------------------
# 1. PENGATURAN
# ------------------------------------------------------------------
st.set_page_config(page_title="JelanTrack Jawa Tengah", page_icon="🛢️", layout="wide")

DATA = Path(__file__).parent / "data"
TUA, BATA, ORANYE, JINGGA, KUNING, TANAH = "#5B2C0E", "#A8480F", "#E07A1F", "#F2A03D", "#F6C445", "#B5835A"
GRADASI = ["#FFF1C9", "#FBCB4F", "#F08A24", "#B94E10", "#5B2C0E"]
WARNA_KELOMPOK = {"Potensi besar": TUA, "Jaringan aktif": ORANYE, "Aktifkan ulang": KUNING, "Kota kecil": TANAH}
WARNA_STATUS = {"Perlu diperiksa": TUA, "Perlu dipantau": ORANYE, "Wajar": KUNING}
KELOMPOK = {
    "Potensi besar": ("Jelantahnya melimpah dan hampir semua bank sampahnya aktif, tetapi jumlahnya masih sedikit.", "Tambah bank sampah baru dan mulai percontohan di sini."),
    "Jaringan aktif": ("Bank sampahnya sudah banyak dan berjalan baik.", "Langsung buka layanan setor jelantah."),
    "Aktifkan ulang": ("Jelantahnya banyak, tetapi banyak bank sampah yang berhenti.", "Dampingi dan hidupkan kembali bank sampahnya."),
    "Kota kecil": ("Jelantahnya sedikit, tetapi bank sampahnya rapat.", "Gabungkan rute jemput dengan kabupaten di sekitarnya."),
}


def angka(nilai, desimal=0):
    """12345.6 -> '12.346' (format Indonesia)."""
    return f"{nilai:,.{desimal}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def rupiah(nilai):
    return ("−" if nilai < 0 else "") + "Rp" + angka(abs(nilai))


# ------------------------------------------------------------------
# 2. DATA DAN PERHITUNGAN
# ------------------------------------------------------------------
@st.cache_data
def muat():
    csv = {n: pd.read_csv(DATA / f"{n}.csv") for n in ("kabkota", "harga_lapangan", "survei_harga", "bank_sampah", "mutu_jelantah", "contoh_setoran")}
    return csv, json.loads((DATA / "batas.geojson").read_text(encoding="utf-8"))


def tandai_janggal(nilai):
    """Status tiap unit dari skor z robust (median dan MAD) pada logaritma nilainya."""
    log = np.log(np.asarray(nilai, dtype=float))
    tengah = np.median(log)
    simpangan = 1.4826 * np.median(np.abs(log - tengah))
    z = (log - tengah) / simpangan if simpangan > 0 else np.zeros_like(log)
    status = np.select([np.abs(z) > 3, np.abs(z) > 2], ["Perlu diperiksa", "Perlu dipantau"], "Wajar")
    return z, status


def harga_bersama(tawaran, harga_jual, ongkos, biaya):
    """Harga tertinggi dari tawaran warga yang masih menutup biaya bank sampah."""
    terbaik = None
    for harga in sorted(tawaran["Harga minimum (Rp/L)"].unique()):
        liter = tawaran.loc[tawaran["Harga minimum (Rp/L)"] <= harga, "Volume (L)"].sum()
        sisa = liter * (harga_jual - ongkos - harga) - biaya
        if sisa >= 0:
            terbaik = {"harga": harga, "liter": liter, "sisa": sisa}
    return terbaik


def titik_impas(jual, beli, ongkos, biaya):
    selisih = jual - beli - ongkos
    return math.ceil(round(biaya / selisih, 6)) if selisih > 0 else None


csv, batas = muat()
kab = csv["kabkota"]

# ------------------------------------------------------------------
# 3. GAYA TAMPILAN
# ------------------------------------------------------------------
st.markdown(
    """
<style>
.block-container {padding-top: 3.2rem; max-width: 1180px;}
.hero {background: linear-gradient(115deg,#4A2410 0%,#7A3E12 42%,#C85F14 78%,#F2A03D 100%); border-radius: 18px; padding: 30px 32px; margin-bottom: 18px;}
.hero h1 {color:#FFF6E3; font-family: Georgia, serif; font-weight: 400; font-size: clamp(28px,5vw,42px); line-height:1.15; margin:0; padding:0;}
.hero p {color:#FFEBC8; font-size:16px; max-width:62ch; margin:12px 0 0;}
.hero b {color:#FFD879;}
.kpi {display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin-bottom:10px;}
.kartu {background:#FFFDF7; border:1px solid #EBD5AE; border-top:4px solid var(--w,#E07A1F); border-radius:14px; padding:16px;}
.kartu small {color:#87603C; font-size:13px; display:block; line-height:1.45;}
.kartu strong {font-family: Georgia, serif; font-weight:400; font-size:28px; color:#5B2C0E; display:block; line-height:1.25;}
.kel {background:#FFFDF7; border:1px solid #EBD5AE; border-left:7px solid var(--w); border-radius:14px; padding:16px; margin-bottom:14px;}
.kel h4 {margin:0; padding:0; color:#5B2C0E;}
.kel p {margin:8px 0 0;}
.kel .langkah {background:#FFF1D2; border-radius:8px; padding:8px 10px;}
.kel small {color:#87603C;}
.catatan {background:#FFF1D2; border-left:4px solid #E07A1F; border-radius:8px; padding:10px 14px; margin:4px 0 14px; color:#4A2410;}
</style>
""",
    unsafe_allow_html=True,
)


def tampil(gambar, tinggi, kunci, **tata_letak):
    """Tampilkan grafik Plotly dengan gaya yang seragam."""
    gambar.update_layout(height=tinggi, margin=dict(l=8, r=8, t=10, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                         font=dict(color="#4A2410", size=13), separators=",.", hoverlabel=dict(bgcolor="#4A2410", font=dict(color="#FFF6E3")),
                         legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title_text=""), dragmode=False)
    gambar.update_xaxes(gridcolor="#F1E1C2", zeroline=False, automargin=True)
    gambar.update_yaxes(gridcolor="#F1E1C2", zeroline=False, automargin=True)
    gambar.update_layout(**tata_letak)
    st.plotly_chart(gambar, width="stretch", key=kunci, theme=None, config={"displayModeBar": False, "scrollZoom": False})


def catatan(teks):
    st.markdown(f'<div class="catatan">{teks}</div>', unsafe_allow_html=True)


def gambar_peta(warna, teks, sorot=None):
    """Peta dari garis batas di data/batas.geojson. warna dan teks: {nama daerah: nilai}."""
    gambar = go.Figure()
    for f in sorted(batas["features"], key=lambda f: f["id"] == sorot):
        x, y = [], []
        for bagian in f["geometry"]["coordinates"]:
            titik = bagian[0] + [bagian[0][0]]
            x += [t[0] for t in titik] + [None]
            y += [t[1] for t in titik] + [None]
        nama_d = f["id"]
        gambar.add_trace(go.Scatter(x=x, y=y, mode="lines", fill="toself", fillcolor=warna.get(nama_d, "#FFFDF7"), hoveron="fills", hoverinfo="text", name=nama_d,
                                    text=teks.get(nama_d, f"<b>{nama_d}</b><br>Belum ada datanya"), showlegend=False,
                                    line=dict(color="#2E1406" if nama_d == sorot else "#FFF6E3", width=3 if nama_d == sorot else 1)))
    return gambar


SUMBU_PETA = dict(xaxis=dict(visible=False, fixedrange=True), yaxis=dict(visible=False, fixedrange=True, scaleanchor="x", scaleratio=1.008))


total = kab["potensi_l_bulan"].sum()
bagian_saf = total * 12 / 365 / 1000 * 0.595 / 887 * 100  # 0,595 L bioavtur per L jelantah; target 887 kL per hari

st.markdown(
    f"""
<div class="hero"><h1>Jelantah dari dapur, bahan bakar untuk pesawat</h1>
<p>Setiap bulan, rumah tangga di Jawa Tengah diperkirakan menghasilkan <b>{angka(total / 1e6, 1)} juta liter</b> minyak jelantah.
JelanTrack menunjukkan di mana jelantah itu berada, bank sampah mana yang siap menampungnya, dan berapa nilainya bagi warga.</p></div>
<div class="kpi">
<div class="kartu" style="--w:{TUA}"><small>Potensi jelantah</small><strong>{angka(total / 1e6, 1)} juta L</strong><small>per bulan, kisaran 10,4–13,6 juta</small></div>
<div class="kartu" style="--w:{BATA}"><small>Rumah tangga yang membuangnya</small><strong>80,5%</strong><small>dari yang menghasilkan jelantah, survei Jawa-Bali</small></div>
<div class="kartu" style="--w:{ORANYE}"><small>Bank sampah yang aktif</small><strong>{angka(kab["bsu_aktif"].sum())}</strong><small>unit, calon titik setor jelantah</small></div>
<div class="kartu" style="--w:{KUNING}"><small>Sumbangan ke bioavtur</small><strong>{angka(bagian_saf, 1)}%</strong><small>dari target Kilang Cilacap 2029, bila semua terkumpul</small></div>
</div>
""",
    unsafe_allow_html=True,
)

tab_peta, tab_wilayah, tab_harga, tab_pantau, tab_cara = st.tabs(["Peta potensi", "Klasterisasi wilayah", "Harga jelantah", "Pantauan data", "Cara kerja"])

# ------------------------------------------------------------------
# 4A. PETA POTENSI
# ------------------------------------------------------------------
with tab_peta:
    kiri, kanan = st.columns([3, 2], gap="large")
    with kanan:
        st.subheader("Rincian daerah")
        nama = sorted(kab["daerah"])
        pilihan = st.selectbox("Pilih daerah", nama, index=nama.index("Kab. Cilacap"))
        d = kab.set_index("daerah").loc[pilihan]
        rincian = {
            "Jelantah per bulan": f"{angka(d.potensi_l_bulan)} L",
            "Kisaran": f"{angka(d.potensi_rendah / 1000)}–{angka(d.potensi_tinggi / 1000)} ribu L",
            "Bank sampah aktif": angka(d.bsu_aktif),
            "Bank sampah tidak aktif": angka(d.bsu_nonaktif),
            "Bank sampah per 100 ribu orang": angka(d.bsu_per_100rb, 1),
            "Jarak ke Kilang Cilacap": f"{angka(d.jarak_cilacap_km)} km",
            "Kelompok wilayah": d.kelompok,
            "Peringkat kesiapan": f"{d.peringkat} dari {len(kab)}",
        }
        st.table(pd.DataFrame({"Keterangan": list(rincian), pilihan: list(rincian.values())}).set_index("Keterangan"))
    with kiri:
        st.subheader("Di mana jelantahnya?")
        isi = {"Jelantah per bulan (ribu liter)": ("potensi_l_bulan", 1000), "Bank sampah aktif": ("bsu_aktif", 1), "Kesiapan lokasi (0–100)": ("skor", 1)}
        judul = st.selectbox("Isi peta", list(isi))
        kolom, pembagi = isi[judul]
        nilai = kab.set_index("daerah")[kolom] / pembagi
        posisi = np.sqrt((nilai - nilai.min()) / (nilai.max() - nilai.min()))  # akar kuadrat agar daerah kecil tetap terlihat bedanya
        warna_peta = dict(zip(nilai.index, sample_colorscale(GRADASI, posisi.tolist())))
        teks_peta = {r.daerah: f"<b>{r.daerah}</b><br>{angka(r.potensi_l_bulan)} L per bulan<br>{angka(r.bsu_aktif)} bank sampah aktif<br>Skor kesiapan {angka(r.skor, 1)}" for r in kab.itertuples()}
        tampil(gambar_peta(warna_peta, teks_peta, pilihan), 400, "peta_potensi", **SUMBU_PETA)
        st.markdown(f'<div style="height:10px;border-radius:9px;background:linear-gradient(90deg,{",".join(GRADASI)})"></div><div style="display:flex;justify-content:space-between;font-size:13px;color:#87603C"><span>{angka(nilai.min())}</span><span>{angka(nilai.max())}</span></div>', unsafe_allow_html=True)

    st.subheader("Sepuluh daerah paling siap untuk memulai")
    st.caption("Skor 0–100 menggabungkan banyaknya jelantah, kekuatan jaringan bank sampah, dan kedekatan dengan Kilang Cilacap.")
    atas = kab.nsmallest(10, "peringkat")[::-1]
    gambar = go.Figure(go.Bar(x=atas["skor"], y=atas["daerah"], orientation="h", marker=dict(color=atas["skor"], colorscale=GRADASI[1:]), text=[angka(v, 1) for v in atas["skor"]], textposition="outside", hovertemplate="%{y}: %{x:.1f}<extra></extra>"))
    tampil(gambar, 380, "skor", xaxis=dict(range=[0, 108], visible=False), yaxis=dict(showgrid=False))

    with st.expander("Lihat semua daerah"):
        st.dataframe(kab[["daerah", "potensi_l_bulan", "bsu_aktif", "bsu_nonaktif", "skor", "kelompok"]].rename(columns={"daerah": "Daerah", "potensi_l_bulan": "Jelantah (L/bulan)", "bsu_aktif": "Bank sampah aktif", "bsu_nonaktif": "Tidak aktif", "skor": "Skor kesiapan", "kelompok": "Kelompok"}), hide_index=True, width="stretch")

# ------------------------------------------------------------------
# 4B. KLASTERISASI WILAYAH
# ------------------------------------------------------------------
with tab_wilayah:
    st.subheader("Setiap wilayah butuh langkah yang berbeda")
    st.caption("Daerah dengan warna sama punya kondisi yang mirip: banyaknya jelantah, jumlah bank sampah, dan seberapa banyak yang masih aktif.")
    gambar = gambar_peta({r.daerah: WARNA_KELOMPOK[r.kelompok] for r in kab.itertuples()}, {r.daerah: f"<b>{r.daerah}</b><br>{r.kelompok}" for r in kab.itertuples()})
    for nama_kel, warna in WARNA_KELOMPOK.items():  # keterangan warna
        gambar.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=nama_kel, marker=dict(color=warna, size=13, symbol="square")))
    tampil(gambar, 460, "peta_kelompok", **SUMBU_PETA)

    lajur = st.columns(2, gap="medium")
    for i, (nama_kel, (ciri, langkah)) in enumerate(KELOMPOK.items()):
        g = kab[kab["kelompok"] == nama_kel].sort_values("potensi_l_bulan", ascending=False)
        lajur[i % 2].markdown(
            f"""<div class="kel" style="--w:{WARNA_KELOMPOK[nama_kel]}"><h4>{nama_kel}</h4>
<small>{len(g)} daerah · {angka(g["potensi_l_bulan"].sum() / 1e6, 1)} juta L per bulan · {angka(g["bsu_aktif"].sum())} bank sampah aktif</small>
<p>{ciri}</p><p class="langkah"><b>Langkahnya:</b> {langkah}</p><p><small>{", ".join(g["daerah"].str.replace("Kab. ", ""))}</small></p></div>""",
            unsafe_allow_html=True)

    st.subheader("Jelantah banyak belum tentu bank sampahnya banyak")
    st.caption("Makin ke kanan, makin banyak jelantahnya. Makin ke atas, makin rapat bank sampahnya.")
    gambar = go.Figure()
    for (nama_kel, warna), simbol in zip(WARNA_KELOMPOK.items(), ["circle", "triangle-up", "square", "diamond"]):
        g = kab[kab["kelompok"] == nama_kel]
        gambar.add_trace(go.Scatter(x=g["potensi_l_bulan"] / 1000, y=g["bsu_per_100rb"], mode="markers", name=nama_kel, text=g["daerah"], marker=dict(color=warna, symbol=simbol, size=13, line=dict(color=TUA, width=0.8)), hovertemplate="<b>%{text}</b><br>%{x:,.0f} ribu L per bulan<br>%{y:.1f} bank sampah per 100 ribu orang<extra></extra>"))
    for nama_d, geser in {"Kab. Cilacap": 20, "Kota Semarang": 20, "Kab. Brebes": -20, "Kab. Banyumas": -20}.items():
        b = kab.set_index("daerah").loc[nama_d]
        gambar.add_annotation(x=b.potensi_l_bulan / 1000, y=math.log10(b.bsu_per_100rb), text=nama_d.replace("Kab. ", ""), showarrow=False, yshift=geser)
    tampil(gambar, 440, "sebaran", xaxis_title="Jelantah (ribu liter per bulan)", yaxis=dict(type="log", title="Bank sampah per 100 ribu orang", tickvals=[0.1, 1, 10, 100], ticktext=["0,1", "1", "10", "100"], gridcolor="#F1E1C2"))

# ------------------------------------------------------------------
# 4C. HARGA JELANTAH
# ------------------------------------------------------------------
with tab_harga:
    st.subheader("Jelantahmu ada harganya")
    st.caption("Harga per liter menurut laporan media 2025–2026. Kota dan waktunya berbeda, jadi bandingkan sebagai gambaran. Harga jual UCollect tidak dipublikasikan.")
    lap = csv["harga_lapangan"][::-1].reset_index(drop=True)
    gambar = go.Figure()
    for i, r in enumerate(lap.itertuples()):
        if pd.notna(r.jual):
            gambar.add_trace(go.Scatter(x=[r.beli, r.jual], y=[i, i], mode="lines", line=dict(color="#F6DCA6", width=10), showlegend=False, hoverinfo="skip"))
        gambar.add_annotation(x=0, xref="paper", y=i + 0.36, text=f"<b>{r.kasus}</b>, {r.tempat} ({r.waktu})", showarrow=False, xanchor="left", font=dict(size=12))
    for kolom_h, nama_h, warna in (("beli", "Diterima warga", KUNING), ("jual", "Harga jual", BATA)):
        g = lap[lap[kolom_h].notna()]
        gambar.add_trace(go.Scatter(x=g[kolom_h], y=g.index, mode="markers+text", name=nama_h, marker=dict(color=warna, size=15, line=dict(color=TUA, width=1)), text=[rupiah(v) for v in g[kolom_h]], textposition="bottom center", cliponaxis=False, hovertemplate=nama_h + ": Rp%{x:,.0f} per liter<extra></extra>"))
    tampil(gambar, 440, "lapangan", xaxis=dict(range=[3600, 7100], visible=False), yaxis=dict(range=[-0.5, len(lap) - 0.4], visible=False))

    st.divider()
    st.subheader("Bentuk harga bersama dari tawaran warga")
    st.write("Isi harga minimum tiap warga. JelanTrack mencari harga tertinggi yang masih menutup biaya bank sampah, lalu semua yang diterima dibayar dengan harga itu.")
    st.caption("Isian awal hanya contoh. Data yang kamu ketik tidak disimpan. Mekanisme ini masih usulan dan perlu diuji di lapangan.")
    kiri, kanan = st.columns([3, 2], gap="large")
    with kiri:
        contoh = pd.DataFrame({"Penyetor": ["Ibu A", "Ibu B", "Ibu C", "Warung D", "Warung E"], "Harga minimum (Rp/L)": [3000, 4000, 5000, 5000, 7000], "Volume (L)": [10.0, 15.0, 20.0, 25.0, 10.0]})
        tawaran = st.data_editor(contoh, num_rows="dynamic", hide_index=True, width="stretch", key="tawaran", column_config={
            "Harga minimum (Rp/L)": st.column_config.NumberColumn(min_value=0, step=100), "Volume (L)": st.column_config.NumberColumn(min_value=0.0, step=1.0)}).dropna(subset=["Harga minimum (Rp/L)", "Volume (L)"])
    with kanan:
        harga_jual = st.slider("Harga jual ke pembeli (Rp/L)", 4000, 10000, 6750, 50, format="Rp%d")
        ongkos = st.slider("Ongkos angkut (Rp/L)", 0, 1000, 0, 50, format="Rp%d")
        biaya = st.slider("Biaya bulanan bank sampah (Rp)", 0, 300000, 100000, 10000, format="Rp%d")
    hasil = harga_bersama(tawaran, harga_jual, ongkos, biaya)
    if hasil:
        diterima = tawaran["Harga minimum (Rp/L)"] <= hasil["harga"]
        a, b, c = st.columns(3)
        a.metric("Harga bersama per liter", rupiah(hasil["harga"]))
        b.metric("Penyetor yang diterima", f"{int(diterima.sum())} dari {len(tawaran)}")
        c.metric("Sisa untuk bank sampah", rupiah(hasil["sisa"]))
        catatan(f"Bank sampah menerima {angka(hasil['liter'], 1)} liter dan membayar warga {rupiah(hasil['liter'] * hasil['harga'])}.")
    else:
        catatan("Belum ada harga yang menutup biaya. Coba tambah volume, turunkan biaya dengan jemput bersama, atau cari harga jual yang lebih baik.")

    st.divider()
    kiri, kanan = st.columns(2, gap="large")
    with kiri:
        st.subheader("Berapa harga minimum yang kamu mau?")
        minimum = st.slider("Harga per liter (Rp)", 1000, 12000, 5000, 100, format="Rp%d")
        s = csv["survei_harga"].query("kelompok == 'Rumah tangga'").sort_values("harga")
        porsi = np.interp(minimum, s["harga"], s["kumulatif"]) * 100
        st.metric("Rumah tangga yang mau menjual", f"{angka(porsi)}%")
        if minimum < 4000:
            catatan("Harga ini di bawah harga lapangan. Kamu berpeluang mendapat lebih.")
        elif minimum <= 6000:
            catatan("Harga ini sesuai dengan harga lapangan, yaitu Rp4.000–6.000 per liter.")
        else:
            catatan("Harga ini di atas harga lapangan. Tawaranmu mungkin belum bisa diterima.")
        x = np.arange(0, 12001, 200)
        gambar = go.Figure(go.Scatter(x=x, y=np.interp(x, s["harga"], s["kumulatif"]) * 100, mode="lines", line=dict(color=BATA, width=3), hovertemplate="Rp%{x:,.0f}: %{y:.0f}%<extra></extra>", showlegend=False))
        gambar.add_vrect(x0=4000, x1=6000, fillcolor=KUNING, opacity=0.3, line_width=0, annotation_text="Harga lapangan", annotation_position="bottom")
        gambar.add_trace(go.Scatter(x=[minimum], y=[porsi], mode="markers", marker=dict(color=TUA, size=15), showlegend=False, hoverinfo="skip"))
        tampil(gambar, 260, "kurva", yaxis=dict(range=[0, 104], ticksuffix="%", gridcolor="#F1E1C2"), xaxis=dict(tickvals=[4000, 8000, 12000], ticktext=["Rp4.000", "Rp8.000", "Rp12.000"], gridcolor="#F1E1C2"))
    with kanan:
        st.subheader("Berapa liter agar tidak rugi?")
        st.caption(f"Liter per bulan, dengan ongkos angkut {rupiah(ongkos)} per liter dan biaya {rupiah(biaya)} per bulan. Ubah lewat penggeser di atas.")
        jual_x, beli_y = [6000, 7000, 8000], [4000, 4500, 5000, 5500, 6000]
        impas = [[titik_impas(j, b_, ongkos, biaya) for j in jual_x] for b_ in beli_y]
        gambar = go.Figure(go.Heatmap(x=[rupiah(v) for v in jual_x], y=[rupiah(v) for v in beli_y], z=[[400 if v is None else min(v, 400) for v in baris] for baris in impas], zmin=20, zmax=400, colorscale=GRADASI, showscale=False, xgap=4, ygap=4, hoverinfo="skip"))
        for y_, baris in zip(beli_y, impas):
            for x_, v in zip(jual_x, baris):
                gambar.add_annotation(x=rupiah(x_), y=rupiah(y_), text="Rugi" if v is None else f"{angka(v)} L", showarrow=False, font=dict(size=15, color="#FFF6E3" if v is None or v > 230 else "#4A2410"))
        tampil(gambar, 380, "impas", xaxis=dict(title="Dijual ke pembeli", side="top", showgrid=False), yaxis=dict(title="Dibayar ke warga", autorange="reversed", showgrid=False))

# ------------------------------------------------------------------
# 4D. PANTAUAN DATA
# ------------------------------------------------------------------
with tab_pantau:
    st.subheader("Unit mana yang diaudit lebih dulu?")
    st.write("Setoran tiap bank sampah dibandingkan dengan jumlah rumah tangga di wilayahnya. Unit yang terlalu tinggi atau terlalu rendah masuk daftar pemeriksaan.")
    berkas = st.file_uploader("Unggah data setoran (CSV dengan kolom unit, rumah_tangga, setoran_l)", type="csv")
    st.download_button("Unduh contoh berkas CSV", (DATA / "contoh_setoran.csv").read_bytes(), "contoh_setoran.csv", "text/csv")
    unit = csv["contoh_setoran"].copy()
    if berkas:
        try:
            unggahan = pd.read_csv(berkas)
            unggahan[["rumah_tangga", "setoran_l"]] = unggahan[["rumah_tangga", "setoran_l"]].apply(pd.to_numeric, errors="coerce")
            unggahan = unggahan.dropna(subset=["unit", "rumah_tangga", "setoran_l"]).query("rumah_tangga > 0 and setoran_l > 0")
            if len(unggahan) < 5:
                catatan("Butuh sedikitnya 5 unit dengan angka lebih dari nol. Grafik di bawah masih memakai data contoh.")
                berkas = None
            else:
                unit = unggahan
        except (KeyError, ValueError):
            catatan("Kolomnya belum sesuai. Pakai nama kolom unit, rumah_tangga, dan setoran_l. Grafik di bawah masih memakai data contoh.")
            berkas = None
    if not berkas:
        catatan("Yang tampil sekarang adalah <b>angka simulasi</b> untuk contoh, bukan data lapangan.")
    per_rumah = unit["setoran_l"] / unit["rumah_tangga"]
    unit["z"], unit["status"] = tandai_janggal(per_rumah)
    unit["kali"] = per_rumah / per_rumah.median()
    unit = unit.assign(jauh=unit["z"].abs()).sort_values("jauh")
    gambar = go.Figure()
    for nama_s, warna in WARNA_STATUS.items():
        g = unit[unit["status"] == nama_s]
        gambar.add_trace(go.Scatter(x=g["kali"], y=g["unit"].astype(str), mode="markers", name=nama_s, marker=dict(color=warna, size=13, line=dict(color=TUA, width=0.8)), customdata=g[["setoran_l", "rumah_tangga"]], hovertemplate="<b>%{y}</b><br>%{x:.1f} kali kebiasaan<br>%{customdata[0]:,.0f} L dari %{customdata[1]:,.0f} rumah tangga<extra></extra>"))
    gambar.add_vline(x=1, line_dash="dash", line_color=BATA)
    tampil(gambar, max(320, 24 * len(unit) + 90), "audit", xaxis=dict(type="log", title="Setoran (1× = sama dengan kebiasaan)", tickvals=[0.25, 0.5, 1, 2, 4, 8], ticktext=["0,25×", "0,5×", "1×", "2×", "4×", "8×"], gridcolor="#F1E1C2"), yaxis=dict(categoryorder="array", categoryarray=unit["unit"].astype(str).tolist(), gridcolor="#F8EBD0"))
    periksa = unit.loc[unit["status"] == "Perlu diperiksa", "unit"].astype(str).tolist()
    catatan("Perlu diperiksa: " + (", ".join(periksa) if periksa else "tidak ada") + ". Tanda ini berarti datanya perlu dicek, bukan bukti kecurangan.")
    st.caption("Dalam uji simulasi, setoran yang digelembungkan empat kali tertangkap sekitar 78%, sedangkan dua kali hanya 18%. Karena itu, audit acak tetap dilakukan.")

    st.divider()
    st.subheader("Contoh pada data bank sampah resmi")
    bs = csv["bank_sampah"].copy()
    bs["kg"] = bs["bsu_ton_hari"] * 1000 / bs["bsu_aktif"]
    bs["z"], bs["status"] = tandai_janggal(bs["kg"])
    bs = bs.sort_values("kg")
    st.write(f"Satu bank sampah biasanya mengelola sekitar **{angka(bs['kg'].median())} kg** sampah per hari. Ada **{(bs['status'] == 'Perlu diperiksa').sum()} daerah** yang angkanya terlalu jauh dari kebiasaan.")
    gambar = go.Figure()
    for nama_s, warna in WARNA_STATUS.items():
        g = bs[bs["status"] == nama_s]
        gambar.add_trace(go.Scatter(x=g["kg"], y=g["daerah"], mode="markers", name=nama_s, marker=dict(color=warna, size=11, line=dict(color=TUA, width=0.7)), customdata=g["provinsi"], hovertemplate="<b>%{y}</b>, %{customdata}<br>%{x:,.1f} kg per bank sampah per hari<extra></extra>"))
    tampil(gambar, 800, "sipsn", xaxis=dict(type="log", title="Kg per bank sampah per hari", tickvals=[1, 10, 100, 1000], ticktext=["1", "10", "100", "1.000"], gridcolor="#F1E1C2"), yaxis=dict(categoryorder="array", categoryarray=bs["daerah"].tolist(), gridcolor="#F8EBD0", dtick=1, tickfont=dict(size=11)))
    st.caption("Angka mencakup semua jenis sampah di Jawa Tengah dan DIY, bukan hanya jelantah.")

    st.divider()
    st.subheader("Mutu jelantah sangat beragam")
    st.caption("Kadar asam lemak bebas. Makin rendah, makin mudah diolah. Garis putus menandai 2%, batas untuk diolah langsung menjadi biodiesel.")
    m = csv["mutu_jelantah"][::-1]
    gambar = go.Figure(go.Bar(x=m["ffa"], y=m["sampel"].replace({"Martabak, Gresik, ": "Martabak Gresik,<br>", "kuliner, ": "kuliner,<br>", "adsorpsi, ": "adsorpsi,<br>", "kuliner Terminal": "kuliner<br>Terminal"}, regex=True), orientation="h", marker_color=[TUA if v > 2 else KUNING for v in m["ffa"]], text=[angka(v, 1) + "%" for v in m["ffa"]], textposition="outside", customdata=m["sumber"], hovertemplate="%{y}<br>%{x:.2f}%<br>%{customdata}<extra></extra>"))
    gambar.add_vline(x=2, line_dash="dash", line_color=BATA, layer="below")
    tampil(gambar, 480, "mutu", xaxis=dict(range=[0, 18], ticksuffix="%", tickvals=[0, 5, 10, 15], tickangle=0, gridcolor="#F1E1C2"), yaxis=dict(showgrid=False))
    st.caption("Dikumpulkan dari beberapa penelitian dengan cara uji yang berbeda, jadi angkanya untuk gambaran umum.")

# ------------------------------------------------------------------
# 4E. CARA KERJA
# ------------------------------------------------------------------
with tab_cara:
    st.subheader("Tiga fungsi yang saling menguatkan")
    st.caption("JelanTrack melengkapi bank sampah dan program pengumpulan yang sudah ada, bukan menggantikannya.")
    fungsi = [("1. Pilih lokasi", "Peta menunjukkan daerah yang jelantahnya banyak dan bank sampahnya siap.", TUA), ("2. Sepakati harga", "Warga mengisi harga minimum, lalu semua yang diterima dibayar dengan satu harga.", ORANYE), ("3. Jaga keaslian", "Setoran tiap unit dibandingkan dengan wilayahnya, lalu yang janggal diperiksa.", KUNING)]
    for lajur_, (judul_, isi_, warna) in zip(st.columns(3), fungsi):
        lajur_.markdown(f'<div class="kel" style="--w:{warna}"><h4>{judul_}</h4><p>{isi_}</p></div>', unsafe_allow_html=True)

    st.subheader("Perjalanan satu jeriken")
    st.caption("Geser untuk melihat catatannya bertambah. Isinya hanya contoh.")
    TAHAP = ["Setor", "Catat", "Uji mutu", "Jemput", "Serah"]
    CERITA = {"Setor": "Warga membawa jelantah yang sudah disaring dan mengisi harga minimumnya.", "Catat": "Petugas mengukur volume, menempel kode QR, lalu mencatat asalnya.", "Uji mutu": "Kadar air dan asam lemak bebas dicek. Jeriken yang belum lolos disaring ulang.", "Jemput": "Beberapa bank sampah dijemput dalam satu rute agar ongkosnya lebih ringan.", "Serah": "Pembeli memindai kode, mencocokkan volumenya, dan melihat riwayat lengkapnya."}
    CATATAN = [("Setor", "Sumber", "12 rumah tangga"), ("Setor", "Harga minimum", "Rp4.000–5.000 per liter"), ("Catat", "Kode jeriken", "CLP-0012"), ("Catat", "Volume", "18,0 L"), ("Uji mutu", "Kadar air", "0,4%"), ("Uji mutu", "Asam lemak bebas", "1,4%"), ("Jemput", "Rute jemput", "4 bank sampah"), ("Serah", "Volume diterima", "17,9 L"), ("Serah", "Status", "Cocok, selisih 0,6%")]
    tahap = st.select_slider("Langkah", TAHAP, value="Setor")
    st.write(CERITA[tahap])
    st.table(pd.DataFrame([(k, v) for t, k, v in CATATAN if TAHAP.index(t) <= TAHAP.index(tahap)], columns=["Catatan", "Isi"]).set_index("Catatan"))

with st.expander("Sumber data dan catatan"):
    st.markdown("""
- Bank sampah: [SIPSN, Kementerian Lingkungan Hidup](https://sampahnasional.kemenlh.go.id/), Desember 2026
- Konsumsi minyak goreng 2026: [BPS](https://www.bps.go.id/id/statistics-table/2/MjEwMyMy/rata-rata-konsumsi-perkapita-seminggu-menurut-kelompok-minyak-dan-kelapa-per-kabupaten-kota.html). Penduduk 2023: [BPS Jawa Tengah](https://jateng.bps.go.id/id/statistics-table/2/NzY2IzI=/jumlah-penduduk-menurut-kabupaten-kota-di-jawa-tengah.html)
- Kebiasaan dan harga yang diharapkan warga: [Traction Energy Asia, 2022](https://tractionenergy.asia/wp-content/uploads/2023/07/Laporan-Penelitian-Minyak-Jelantah-Jawa-Bali-compressed.pdf)
- Harga di lapangan: tautan tiap kasus ada di berkas `data/harga_lapangan.csv`
- Target bioavtur: [ANTARA, 2026](https://www.antaranews.com/berita/5404162/biorefinery-cilacap-mengolah-jelantah-menjadi-bioavtur-untuk-langit-biru-indonesia). Batas peta: geoBoundaries

Potensi jelantah adalah nilai tengah simulasi untuk rumah tangga, belum termasuk warung dan restoran. Kebiasaan warga diambil dari survei Jawa-Bali, bukan khusus Jawa Tengah.
Kota Surakarta tidak dihitung karena tidak ada dalam data bank sampah. Jarak ke kilang diukur garis lurus.
""")
