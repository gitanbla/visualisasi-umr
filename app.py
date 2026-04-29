import dash
from dash import dcc, html, Input, Output
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import dash_bootstrap_components as dbc

# ==========================================
# 1. PERSIAPAN & PEMROSESAN DATA
# ==========================================

file_excel = "analisis keterjangkauan kpr.xlsx"

# A. Memuat Data Tahunan (Sheet 2020 - 2025)
df_yearly = {}
for year in range(2020, 2026):
    df_yearly[year] = pd.read_excel(file_excel, sheet_name=str(year))

# B. Memuat Data Sektor Pekerja (SEMUA KOTA)
df_pekerja = pd.read_excel(file_excel, sheet_name="jumlah pekerja")
# Diurutkan berdasarkan jumlah pekerja manufaktur terbanyak
df_pekerja = df_pekerja.sort_values(by='Sektor Manufaktur/Industri (2)', ascending=True)

# C. Data Makroekonomi & PUPR
df_macro = pd.DataFrame({
    'Tahun': [2020, 2021, 2022, 2023, 2024, 2025],
    'Inflasi': [1.35, 1.77, 6.52, 2.98, 2.45, 2.93],
    'Tabungan': [279077862, 311167679, 325000000, 340000000, 350000000, 362157215],
    'Pinjaman': [162713379, 169056549, 185000000, 200000000, 215000000, 232963955]
})

# Hitung jumlah kabupaten "Tidak Terjangkau" per tahun
tidak_terjangkau_counts = []
for year in range(2020, 2026):
    df_temp = df_yearly[year]
    # Antisipasi typo penulisan nama kolom di Excel
    col_status = 'KELUARGA KECIL' if 'KELUARGA KECIL' in df_temp.columns else 'KELURGA KECIL'
    count = len(df_temp[df_temp[col_status] == 'Tidak Terjangkau'])
    tidak_terjangkau_counts.append(count)
df_macro['Kab_Tidak_Terjangkau'] = tidak_terjangkau_counts

# Daftar kota untuk dropdown
daftar_kota = sorted(df_yearly[2024]['KABUPATEN/KOTA'].unique())

# ==========================================
# 2. INISIALISASI DASH APP & LAYOUT
# ==========================================

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.FLATLY])

app.layout = dbc.Container([
    # Judul
    dbc.Row(dbc.Col(html.Div([
        html.H1("DASHBOARD ANALISIS KETERJANGKAUAN HUNIAN JAWA TIMUR", className="text-center fw-bold mt-4", style={'color': '#2c3e50'}),
        html.H4("Evaluasi Housing Affordability Berdasarkan UMK (2020-2025)", className="text-center text-muted mb-4")
    ]), width=12)),

    # Kontrol Interaktif (Slicer)
    dbc.Card(dbc.CardBody(dbc.Row([
        dbc.Col([
            html.Label("Pilih Tahun:", className="fw-bold"),
            dcc.Slider(id='slider-tahun', min=2020, max=2025, step=1,
                       marks={i: {'label': str(i)} for i in range(2020, 2026)}, value=2024, className="mt-2")
        ], md=6),
        dbc.Col([
            html.Label("Pilih Kabupaten/Kota (Slicer):", className="fw-bold"),
            dcc.Dropdown(id='dropdown-kota', options=[{'label': k, 'value': k} for k in daftar_kota],
                         value='KABUPATEN SIDOARJO', clearable=False, className="mt-2")
        ], md=6)
    ])), className="mb-4 shadow-sm border-0"),

    # Baris 1: Peta & Waterfall
    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5("Sebaran Keterjangkauan Spasial", className="text-center m-0")),
            dbc.CardBody(html.Img(id='gambar-peta', className="img-fluid rounded shadow-sm"))
        ], className="h-100 shadow-sm border-0"), md=6),

        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5("Sisa Gaji (Residual Income) Per Bulan", className="text-center m-0")),
            dbc.CardBody(dcc.Graph(id='waterfall-chart'))
        ], className="h-100 shadow-sm border-0"), md=6),
    ], className="mb-4"),

    # Baris 2: Tren UMK (Sesuai Slicer) & Makroekonomi
    dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5(id='judul-tren-umk', className="text-center m-0")), # Judul otomatis
            dbc.CardBody(dcc.Graph(id='bar-trend-umk'))
        ], className="h-100 shadow-sm border-0"), md=6),

        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5("Korelasi Makroekonomi: Inflasi vs Daerah Tidak Terjangkau", className="text-center m-0")),
            dbc.CardBody(dcc.Graph(id='combo-chart'))
        ], className="h-100 shadow-sm border-0"), md=6),
    ], className="mb-4"),

    # Baris 3: Menampilkan SELURUH 38 KOTA (Bentuk Vertikal Memanjang)
    dbc.Row([
        # Kolom Kiri: Disparitas UMK 38 Kota
        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5("Perbandingan UMK 38 Kabupaten/Kota", className="text-center m-0")),
            dbc.CardBody(dcc.Graph(id='bar-umk-all', style={'height': '800px'})) # SET HEIGHT 800px
        ], className="shadow-sm border-0 mb-5"), md=6),

        # Kolom Kanan: Sektor Pekerja 38 Kota
        dbc.Col(dbc.Card([
            dbc.CardHeader(html.H5("Komposisi Sektor Pekerjaan (38 Daerah)", className="text-center m-0")),
            dbc.CardBody(dcc.Graph(id='stacked-bar-pekerja', style={'height': '800px'})) # SET HEIGHT 800px
        ], className="shadow-sm border-0 mb-5"), md=6)
    ])
], fluid=True, style={'backgroundColor': '#f8f9fa', 'padding': '20px'})

# ==========================================
# 3. CALLBACKS (LOGIKA INTERAKSI)
# ==========================================

@app.callback(
    [Output('gambar-peta', 'src'),
     Output('waterfall-chart', 'figure'),
     Output('bar-trend-umk', 'figure'),
     Output('judul-tren-umk', 'children'),
     Output('bar-umk-all', 'figure')],
    [Input('slider-tahun', 'value'),
     Input('dropdown-kota', 'value')]
)
def update_dynamic_visuals(tahun, kota):
    # 1. Update Peta
    src_peta = f"/assets/peta_jatim_{tahun}.png"
    
    # 2. Update Waterfall (Untuk 1 Kota Terpilih)
    df_current = df_yearly[tahun]
    row = df_current[df_current['KABUPATEN/KOTA'] == kota].iloc[0]
    col_umk_now = [c for c in df_current.columns if 'UMK' in c][0]
    
    val_umk = row[col_umk_now]
    val_kpr = row['CICILAN KPR BULANAN']
    val_gk_keluarga = row['GARIS KEMISKINAN'] * 3
    val_sisa = val_umk - val_kpr - val_gk_keluarga
    
    col_status = 'KELUARGA KECIL' if 'KELUARGA KECIL' in row else 'KELURGA KECIL'
    status_text = row[col_status]
    
    fig_wf = go.Figure(go.Waterfall(
        orientation="v", measure=["relative", "relative", "relative", "total"],
        x=["UMK", "Cicilan KPR", "Kebutuhan Minimum", "Sisa Gaji"],
        y=[val_umk, -val_kpr, -val_gk_keluarga, val_sisa],
        decreasing={"marker": {"color": "#e74c3c"}},
        increasing={"marker": {"color": "#2ecc71"}},
        totals={"marker": {"color": "#3498db" if val_sisa > 0 else "#c0392b"}},
        textposition="outside", texttemplate="%{y:,.0f}"
    ))
    fig_wf.update_layout(title=f"Analisis Keuangan di {kota} ({tahun})<br>Status: {status_text}", template="plotly_white")

    # 3. Tren UMK (Riwayat 2020-2025 KHUSUS UNTUK KOTA YANG DIPILIH DI SLICER)
    umk_history = []
    for y in range(2020, 2026):
        df_y = df_yearly[y]
        col_u = [c for c in df_y.columns if 'UMK' in c][0]
        val = df_y[df_y['KABUPATEN/KOTA'] == kota].iloc[0][col_u]
        umk_history.append(val)
    
    fig_trend_umk = px.bar(x=[2020, 2021, 2022, 2023, 2024, 2025], y=umk_history, text_auto='.2s')
    fig_trend_umk.update_traces(marker_color='#3498db')
    fig_trend_umk.update_layout(template="plotly_white", xaxis_title="Tahun", yaxis_title="UMK (Rupiah)")
    judul_trend = f"Riwayat Kenaikan UMK di {kota} (2020-2025)"

    # 4. Perbandingan UMK SEMUA 38 KOTA (Bentuk Horizontal Memanjang)
    df_sorted = df_current.sort_values(by=col_umk_now, ascending=True)
    
    # Logic Highlight: Kota yang dipilih di Slicer warnanya Merah, yang lain Abu-abu terang
    colors = ['#e74c3c' if c == kota else '#bdc3c7' for c in df_sorted['KABUPATEN/KOTA']]
    
    fig_bar_all = go.Figure(go.Bar(
        x=df_sorted[col_umk_now], y=df_sorted['KABUPATEN/KOTA'],
        orientation='h', marker_color=colors,
        text=df_sorted[col_umk_now], textposition='inside', texttemplate='%{x:,.0f}'
    ))
    
    # Menerapkan Automargin dan Height agar teks tidak saling tumpuk
    fig_bar_all.update_layout(
        template="plotly_white",
        height=800, 
        margin=dict(l=10, r=20, t=30, b=20),
        yaxis=dict(automargin=True, title=""), 
        title=f"Peringkat UMK Se-Jawa Timur ({tahun})"
    )

    return src_peta, fig_wf, fig_trend_umk, judul_trend, fig_bar_all

@app.callback(
    [Output('combo-chart', 'figure'),
     Output('stacked-bar-pekerja', 'figure')],
    [Input('slider-tahun', 'value')]
)
def update_static_visuals(_):
    # 5. Combo Chart Makroekonomi
    fig_combo = go.Figure()
    fig_combo.add_trace(go.Bar(x=df_macro['Tahun'], y=df_macro['Kab_Tidak_Terjangkau'], name="Kab. Tidak Terjangkau", marker_color='#f39c12', yaxis='y1'))
    fig_combo.add_trace(go.Scatter(x=df_macro['Tahun'], y=df_macro['Inflasi'], name="Inflasi (%)", mode='lines+markers', line=dict(color='#c0392b', width=4), yaxis='y2'))
    fig_combo.update_layout(template="plotly_white", yaxis2=dict(overlaying='y', side='right', showgrid=False))

    # 6. Stacked Bar Sektor Pekerja SEMUA 38 KOTA
    fig_stacked = px.bar(
        df_pekerja, 
        x=['Sektor Pertanian (1)', 'Sektor Manufaktur/Industri (2)', 'Sektor Jasa (3)'], 
        y='Kabupaten/Kota', orientation='h'
    )
    
    # Menerapkan Automargin dan Height
    fig_stacked.update_layout(
        template="plotly_white", 
        height=800, 
        legend=dict(orientation="h", y=1.02, x=0),
        margin=dict(l=10, r=20, t=30, b=20),
        yaxis=dict(automargin=True, title="")
    )

    return fig_combo, fig_stacked

if __name__ == '__main__':
    app.run(debug=True)