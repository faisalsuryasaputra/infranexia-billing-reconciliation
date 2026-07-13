import os
import glob
import streamlit as st
import pandas as pd
import plotly.express as px

# ==========================================
# KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="Dashboard Analytics Invoicing TIF-4",
    page_icon="📊",
    layout="wide"
)

# ==========================================
# FUNGSI HELPER
# ==========================================
def format_rupiah(angka):
    """Fungsi untuk memformat angka ke dalam format Rupiah (titik sebagai pemisah ribuan)."""
    if pd.isna(angka):
        return "Rp 0"
    # Format angka dengan koma sebagai pemisah ribuan, lalu replace koma dengan titik
    return f"Rp {angka:,.0f}".replace(",", ".")

def get_latest_file():
    """Mencari file laporan terbaru di folder static/history"""
    history_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'history')
    search_pattern = os.path.join(history_dir, 'Hasil_TIF4_*.xlsx')
    list_of_files = glob.glob(search_pattern)
    
    if list_of_files:
        # Ambil file terbaru berdasarkan waktu modifikasi
        return max(list_of_files, key=os.path.getmtime)
    return None

@st.cache_data
def load_data(file_path):
    """
    Fungsi untuk meload data. Memanfaatkan file_path sebagai cache key.
    """
    if file_path:
        try:
            return pd.read_excel(file_path, sheet_name="DATA_DASHBOARD")
        except ValueError:
            st.error(f"File {os.path.basename(file_path)} merupakan format lama. Silakan proses ulang file mentah Anda di website agar formatnya diperbarui.")
        except Exception as e:
            st.error(f"Gagal membaca file: {e}")
            
    # Data dummy ini digunakan apabila belum ada file sama sekali
    data = {
        'OLO': ['Telkomsel', 'Indosat', 'XL', 'Telkomsel', 'Indosat', 'Smartfren', 'XL'],
        'LOKASI': ['Jakarta', 'Bandung', 'Jakarta', 'Surabaya', 'Surabaya', 'Bandung', 'Semarang'],
        'STATUS': ['Layanan Existing', 'Penambahan SSL Baru', 'Layanan Existing', 'Penambahan SSL Baru', 'Layanan Existing', 'Layanan Existing', 'Penambahan SSL Baru'],
        'TAGIHAN_OTC': [1000000, 2000000, 0, 1500000, 0, 500000, 2500000],
        'RECURRING_RAPEL': [5000000, 4000000, 3000000, 6000000, 2500000, 1500000, 3500000],
        'SUB_TOTAL': [6000000, 6000000, 3000000, 7500000, 2500000, 2000000, 6000000]
    }
    return pd.DataFrame(data)

# ==========================================
# MAIN APP
# ==========================================
def main():
    st.title("Dashboard Analytics Invoicing TIF-4")
    st.markdown("---")

    # 1. Load Data
    latest_file = get_latest_file()
    if latest_file:
        st.toast(f"Membaca data dari: {os.path.basename(latest_file)}", icon="✅")
    else:
        st.warning("Belum ada file laporan di riwayat (history). Menampilkan data contoh (dummy data).")
        
    df = load_data(latest_file)

    # Pastikan kolom-kolom yang dibutuhkan ada dalam dataframe
    required_columns = ['OLO', 'LOKASI', 'STATUS', 'TAGIHAN_OTC', 'RECURRING_RAPEL', 'SUB_TOTAL']
    missing_cols = [col for col in required_columns if col not in df.columns]
    
    if missing_cols:
        st.error(f"Kolom berikut tidak ditemukan pada data: {', '.join(missing_cols)}")
        st.stop()

    # 2. Sidebar Filter
    st.sidebar.header("Filter Data")
    
    # Filter OLO
    olo_options = sorted(df['OLO'].dropna().unique().tolist())
    selected_olo = st.sidebar.multiselect(
        "Pilih OLO",
        options=olo_options,
        default=olo_options
    )

    # Filter LOKASI
    lokasi_options = sorted(df['LOKASI'].dropna().unique().tolist())
    selected_lokasi = st.sidebar.multiselect(
        "Pilih LOKASI",
        options=lokasi_options,
        default=lokasi_options
    )

    # Terapkan Filter
    df_filtered = df[
        (df['OLO'].isin(selected_olo)) &
        (df['LOKASI'].isin(selected_lokasi))
    ]

    # 3. KPI Metrics (Scorecard)
    # Kalkulasi Metrics
    total_revenue = df_filtered['SUB_TOTAL'].sum() if not df_filtered.empty else 0
    total_otc = df_filtered['TAGIHAN_OTC'].sum() if not df_filtered.empty else 0
    total_mrc = df_filtered['RECURRING_RAPEL'].sum() if not df_filtered.empty else 0

    # Tampilkan Metrics menggunakan kolom
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(label="Total Revenue", value=format_rupiah(total_revenue))
    with col2:
        st.metric(label="Total Revenue OTC", value=format_rupiah(total_otc))
    with col3:
        st.metric(label="Total Revenue MRC/Recurring", value=format_rupiah(total_mrc))
        
    st.markdown("---")

    # 4. Visualisasi (Charts)
    if not df_filtered.empty:
        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            st.subheader("Revenue berdasarkan OLO")
            
            # Agregasi data untuk bar chart
            df_bar = df_filtered.groupby('OLO', as_index=False)['SUB_TOTAL'].sum()
            df_bar = df_bar.sort_values(by='SUB_TOTAL', ascending=False)
            
            fig_bar = px.bar(
                df_bar,
                x='OLO',
                y='SUB_TOTAL',
                text_auto='.2s',
                color='OLO',
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            fig_bar.update_layout(
                showlegend=False, 
                xaxis_title="Mitra (OLO)", 
                yaxis_title="Total Revenue (Rp)"
            )
            # Menyesuaikan hover template agar format angkanya jelas
            fig_bar.update_traces(hovertemplate="<b>%{x}</b><br>Revenue: Rp %{y:,.0f}<extra></extra>")
            
            st.plotly_chart(fig_bar, use_container_width=True)

        with chart_col2:
            st.subheader("Komposisi Layanan (Status)")
            
            # Agregasi data untuk donut chart
            df_pie = df_filtered.groupby('STATUS', as_index=False)['SUB_TOTAL'].sum()
            
            fig_pie = px.pie(
                df_pie,
                names='STATUS',
                values='SUB_TOTAL',
                hole=0.4, # Membuat Pie chart menjadi Donut chart
                color_discrete_sequence=px.colors.qualitative.Set2
            )
            fig_pie.update_traces(
                textposition='inside', 
                textinfo='percent+label',
                hovertemplate="<b>%{label}</b><br>Revenue: Rp %{value:,.0f}<br>Proporsi: %{percent}<extra></extra>"
            )
            fig_pie.update_layout(showlegend=False)
            
            st.plotly_chart(fig_pie, use_container_width=True)
            
    else:
        st.info("💡 Data tidak tersedia untuk kombinasi filter yang dipilih.")

    st.markdown("---")

    # 5. Data Table
    st.subheader("Rincian Data Mentah")
    if not df_filtered.empty:
        # Kita format terlebih dahulu kolom-kolom yang berkaitan dengan Rupiah 
        # dengan menggunakan method Pandas Styling
        styled_df = df_filtered.style.format({
            'TAGIHAN_OTC': format_rupiah,
            'RECURRING_RAPEL': format_rupiah,
            'SUB_TOTAL': format_rupiah
        })
        
        st.dataframe(styled_df, use_container_width=True, height=500, hide_index=True)
    else:
        st.warning("Tidak ada rincian data untuk ditampilkan.")

if __name__ == "__main__":
    main()
