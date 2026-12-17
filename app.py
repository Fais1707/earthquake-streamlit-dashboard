
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine, text

st.set_page_config(
    page_title="Earthquake Monitoring Dashboard",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 Earthquake Monitoring Dashboard")
st.caption("Dashboard pemantauan data gempa bumi dari USGS")


# Koneksi ke Supabase
@st.cache_resource
def get_engine():
    db = st.secrets["database"]

    connection_string = (
        f"postgresql+psycopg2://{db['user']}:{db['password']}"
        f"@{db['host']}:{db['port']}/{db['dbname']}?sslmode=require"
    )

    return create_engine(connection_string)


# Mengambil data dari Supabase
@st.cache_data(ttl=300)
def load_data():
    engine = get_engine()

    with engine.connect() as conn:
        df_clean = pd.read_sql(
            text("SELECT * FROM public.earthquakes_clean ORDER BY event_time DESC"),
            conn
        )

        df_summary = pd.read_sql(
            text("SELECT * FROM public.earthquakes_summary"),
            conn
        )

        df_depth_summary = pd.read_sql(
            text("SELECT * FROM public.earthquakes_depth_summary"),
            conn
        )

    return df_clean, df_summary, df_depth_summary


try:
    df_clean, df_summary, df_depth_summary = load_data()

    if df_clean.empty:
        st.warning("Belum ada data gempa.")
        st.stop()

    # Filter Data
    st.sidebar.header("Filter Data")

    min_magnitude = st.sidebar.slider(
        "Minimal Magnitudo",
        min_value=0.0,
        max_value=10.0,
        value=0.0,
        step=0.1
    )

    search_place = st.sidebar.text_input("Cari Lokasi Gempa")

    # Membuat kategori magnitudo
    df_clean["magnitude_category"] = pd.cut(
        df_clean["magnitude"],
        bins=[-float("inf"), 3, 4, 5, float("inf")],
        labels=["Minor", "Light", "Moderate", "Strong"],
        right=False
    )

    # Filter kategori magnitudo
    magnitude_category = st.sidebar.selectbox(
        "Kategori Magnitudo",
        ["Semua Kategori", "Minor", "Light", "Moderate", "Strong"]
    )

    # Menerapkan filter
    df_filtered = df_clean[
        df_clean["magnitude"].fillna(0) >= min_magnitude
    ]

    if search_place:
        df_filtered = df_filtered[
            df_filtered["place"].str.contains(
                search_place, case=False, na=False
            )
        ]

    if magnitude_category != "Semua Kategori":
        df_filtered = df_filtered[
            df_filtered["magnitude_category"] == magnitude_category
        ]

    # Ringkasan KPI
    col1, col2, col3 = st.columns(3)

    col1.metric("Total Gempa", f"{len(df_filtered):,}")

    col2.metric(
        "Rata-rata Magnitudo",
        f"{df_filtered['magnitude'].mean():.2f}"
        if not df_filtered.empty else "-"
    )

    col3.metric(
        "Magnitudo Terbesar",
        f"{df_filtered['magnitude'].max():.2f}"
        if not df_filtered.empty else "-"
    )

    st.divider()

    # Grafik kategori magnitudo
    st.subheader("Distribusi Kategori Magnitudo")

    fig_summary = px.bar(
        df_summary,
        x="magnitude_category",
        y="total_events",
        color="magnitude_category",
        labels={
            "magnitude_category": "Kategori Magnitudo",
            "total_events": "Jumlah Gempa"
        },
        title="Jumlah Gempa Berdasarkan Kategori Magnitudo"
    )

    st.plotly_chart(fig_summary, use_container_width=True)

    # Grafik distribusi kedalaman
    st.subheader("Distribusi Gempa Berdasarkan Kedalaman")

    fig_depth = px.bar(
        df_depth_summary,
        x="depth_category",
        y="total_events",
        color="depth_category",
        text="total_events",
        labels={
            "depth_category": "Kategori Kedalaman",
            "total_events": "Jumlah Gempa"
        },
        title="Jumlah Gempa Berdasarkan Kategori Kedalaman"
    )

    st.plotly_chart(fig_depth, use_container_width=True)

    # Tabel ringkasan kedalaman
    st.subheader("Statistik Kedalaman Gempa")

    st.dataframe(
        df_depth_summary[
            ["depth_category", "total_events", "average_magnitude"]
        ],
        use_container_width=True
    )

    # Peta lokasi gempa
    st.subheader("Peta Persebaran Gempa")

    map_data = df_filtered.dropna(
        subset=["latitude", "longitude"]
    )

    st.map(
        map_data,
        latitude="latitude",
        longitude="longitude",
        size="magnitude"
    )

    # Tabel data gempa
    st.subheader("Data Gempa Terbaru")

    st.dataframe(
        df_filtered[
            [
                "event_time",
                "place",
                "magnitude",
                "depth_km",
                "magnitude_type",
                "alert"
            ]
        ],
        use_container_width=True
    )

    st.caption("Sumber data: USGS Earthquake API")

except Exception as e:
    st.error(f"Gagal memuat dashboard: {e}")
    st.info("Periksa konfigurasi koneksi database Supabase.")
