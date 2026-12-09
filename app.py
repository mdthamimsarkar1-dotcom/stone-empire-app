import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import pytz
import re
import io

# ---------------------------------------------------------
# 1. PAGE CONFIGURATION & RESPONSIVE ROYAL THEME
# ---------------------------------------------------------
st.set_page_config(
    page_title="Stone Empire Marketing Sdn Bhd | Inventory System",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for Royal Navy-Blue & Gold Theme (Mobile & Desktop Responsive)
st.markdown("""
<style>
    /* Main Background */
    .stApp {
        background-color: #F4F6F9;
    }
    
    /* Top Brand Banner */
    .brand-header {
        background: linear-gradient(135deg, #0A192F 0%, #112240 100%);
        padding: 22px 20px;
        border-radius: 12px;
        border-bottom: 4px solid #D4AF37;
        text-align: center;
        margin-bottom: 20px;
        box-shadow: 0 4px 12px rgba(10, 25, 47, 0.15);
    }
    .brand-title {
        color: #D4AF37;
        font-size: 26px;
        font-weight: 800;
        margin: 0;
        letter-spacing: 0.5px;
    }
    .brand-subtitle {
        color: #E6F1FF;
        font-size: 14px;
        margin-top: 6px;
        font-weight: 400;
    }

    /* KPI Summary Cards */
    .kpi-card {
        background: #FFFFFF;
        border-radius: 10px;
        padding: 16px 18px;
        border-left: 5px solid #0A192F;
        border-top: 1px solid #E2E8F0;
        border-right: 1px solid #E2E8F0;
        border-bottom: 1px solid #E2E8F0;
        box-shadow: 0 2px 6px rgba(0,0,0,0.05);
        margin-bottom: 10px;
    }
    .kpi-card-gold {
        border-left: 5px solid #D4AF37;
    }
    .kpi-card-danger {
        border-left: 5px solid #C53030;
    }
    .kpi-label {
        color: #4A5568;
        font-size: 13px;
        font-weight: 600;
        text-transform: uppercase;
        margin-bottom: 4px;
    }
    .kpi-value {
        color: #0A192F;
        font-size: 24px;
        font-weight: 800;
        margin: 0;
    }

    /* Auto Sq.ft Calculator Box */
    .sqft-box {
        background: linear-gradient(135deg, #0A192F 0%, #172A45 100%);
        color: #FFFFFF;
        padding: 14px 18px;
        border-radius: 10px;
        border: 1.5px solid #D4AF37;
        margin: 10px 0 16px 0;
        text-align: center;
    }
    .sqft-highlight {
        color: #D4AF37;
        font-size: 20px;
        font-weight: 800;
    }

    /* Section Headings */
    .section-title {
        color: #0A192F;
        font-size: 19px;
        font-weight: 700;
        border-left: 4px solid #D4AF37;
        padding-left: 10px;
        margin: 18px 0 12px 0;
    }

    /* Primary Submit Button */
    div.stButton > button:first-child {
        background: linear-gradient(135deg, #0A192F 0%, #112240 100%);
        color: #D4AF37;
        border: 1.5px solid #D4AF37;
        font-weight: 700;
        font-size: 16px;
        padding: 10px 24px;
        border-radius: 8px;
        width: 100%;
        transition: all 0.3s ease;
    }
    div.stButton > button:first-child:hover {
        background: #D4AF37;
        color: #0A192F;
        border-color: #0A192F;
    }

    /* Official Company Footer */
    .company-footer {
        text-align: center;
        padding: 18px 10px;
        margin-top: 35px;
        border-top: 2px solid #D4AF37;
        color: #0A192F;
        font-weight: 700;
        font-size: 14px;
        background-color: #FFFFFF;
        border-radius: 8px;
    }

    /* Mobile Optimization */
    @media (max-width: 768px) {
        .brand-title { font-size: 20px; }
        .brand-subtitle { font-size: 12px; }
        .kpi-value { font-size: 20px; }
        .sqft-highlight { font-size: 17px; }
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. GOOGLE SHEETS CONNECTION
# ---------------------------------------------------------
SHEET_NAME = "Stone_Empire_Database"
EXPECTED_HEADERS = [
    "Date & Time", "Category", "Slab Name", "Slab Size",
    "Entry Type", "Pieces", "Wastage (Sq.ft)", "Remarks"
]

@st.cache_resource
def get_gsheet_client():
    scopes = [
        "https://googleapis.com",
        "https://googleapis.com"
    ]
    creds_dict = dict(st.secrets["gcp_service_account"])
    creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    return gspread.authorize(creds)

def get_worksheet():
    client = get_gsheet_client()
    sheet = client.open(SHEET_NAME).sheet1
    return sheet

def load_data():
    try:
        ws = get_worksheet()
        raw_values = ws.get_all_values()
        if not raw_values or len(raw_values) < 2:
            return pd.DataFrame(columns=EXPECTED_HEADERS)
        
        headers = [str(h).strip() for h in raw_values[0]]
        df = pd.DataFrame(raw_values[1:], columns=headers)
        df = df.loc[:, ~df.columns.duplicated()]
        
        for col in EXPECTED_HEADERS:
            if col not in df.columns:
                df[col] = 0 if col in ["Pieces", "Wastage (Sq.ft)"] else ""
                
        df["Slab Size"] = df["Slab Size"].astype(str).str.strip()
        df["Pieces"] = pd.to_numeric(df["Pieces"], errors="coerce").fillna(0)
        df["Wastage (Sq.ft)"] = pd.to_numeric(df["Wastage (Sq.ft)"], errors="coerce").fillna(0.0)
        return df
    except Exception as e:
        st.error(f"Database Connection Notice: {e}")
        return pd.DataFrame(columns=EXPECTED_HEADERS)

# ---------------------------------------------------------
# 3. AUTO SQ.FT CALCULATOR HELPER
# ---------------------------------------------------------
def calculate_sqft(size_str, pieces=1):
    """Extracts width & height in mm (e.g., 2200x4000) and converts to Sq.ft."""
    if not size_str:
        return 0.0, 0.0
    numbers = re.findall(r"\d+(?:\.\d+)?", str(size_str))
    if len(numbers) >= 2:
        w_mm = float(numbers[0])
        h_mm = float(numbers[1])
        # 1 Sq.ft = 92903.04 Sq.mm
        per_slab_sqft = (w_mm * h_mm) / 92903.04
        total_sqft = per_slab_sqft * float(pieces)
        return round(per_slab_sqft, 2), round(total_sqft, 2)
    return 0.0, 0.0

# ---------------------------------------------------------
# 4. HEADER BANNER
# ---------------------------------------------------------
st.markdown("""
<div class="brand-header">
    <div class="brand-title">🏛️ STONE EMPIRE MARKETING SDN BHD</div>
    <div class="brand-subtitle">Slab Inventory & CNC Cutting Wastage Management System</div>
</div>
""", unsafe_allow_html=True)

# Load current data
df = load_data()

# Malaysia Timezone
kl_tz = pytz.timezone("Asia/Kuala_Lumpur")
now_kl = datetime.now(kl_tz)
today_str = now_kl.strftime("%Y-%m-%d")

# ---------------------------------------------------------
# 5. TOP KPI SUMMARY CARDS (BOSS LIVE OVERVIEW)
# ---------------------------------------------------------
total_in = df[df["Entry Type"] == "Stock In"]["Pieces"].sum() if not df.empty else 0
total_cut = df[df["Entry Type"] == "Cutting"]["Pieces"].sum() if not df.empty else 0
total_out = df[df["Entry Type"] == "Stock Out"]["Pieces"].sum() if not df.empty else 0
net_available = total_in - (total_cut + total_out)

today_cutting = df[
    (df["Entry Type"] == "Cutting") & 
    (df["Date & Time"].astype(str).str.startswith(today_str))
]["Pieces"].sum() if not df.empty else 0

total_wastage = df["Wastage (Sq.ft)"].sum() if not df.empty else 0.0

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">📥 Total Stock In</div>
        <div class="kpi-value">{int(total_in)} <span style="font-size:14px;color:#718096;">Pcs</span></div>
    </div>
    """, unsafe_allow_html=True)
with k2:
    st.markdown(f"""
    <div class="kpi-card kpi-card-gold">
        <div class="kpi-label">📦 Net Stock Available</div>
        <div class="kpi-value">{int(net_available)} <span style="font-size:14px;color:#718096;">Pcs</span></div>
    </div>
    """, unsafe_allow_html=True)
with k3:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">🪚 Today CNC Cutting</div>
        <div class="kpi-value">{int(today_cutting)} <span style="font-size:14px;color:#718096;">Pcs</span></div>
    </div>
    """, unsafe_allow_html=True)
with k4:
    st.markdown(f"""
    <div class="kpi-card kpi-card-danger">
        <div class="kpi-label">⚠️ Total Wastage</div>
        <div class="kpi-value">{total_wastage:,.2f} <span style="font-size:14px;color:#718096;">Sq.ft</span></div>
    </div>
    """, unsafe_allow_html=True)

# ---------------------------------------------------------
# 6. MAIN LAYOUT: ENTRY FORM & LIVE DASHBOARD
# ---------------------------------------------------------
left_col, right_col = st.columns([1, 1.4], gap="large")

with left_col:
    st.markdown('<div class="section-title">📝 Daily Stock & Cutting Entry</div>', unsafe_allow_html=True)
    
    category = st.selectbox(
        "Stone Category",
        ["Marble", "Granite", "Quartz", "Sintered Stone", "Onyx", "Travertine", "Other"]
    )
    slab_name = st.text_input("Slab Name / Code", placeholder="e.g. Volakas White / Calacatta Gold")
    
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        slab_size = st.text_input("Slab Size (mm)", value="2200x4000", placeholder="e.g. 2200x4000")
    with col_s2:
        pieces = st.number_input("Quantity (Pieces)", min_value=0, step=1, value=1)

    # Live Auto Sq.ft Display
    per_sqft, total_sqft = calculate_sqft(slab_size, pieces)
    if per_sqft > 0:
        st.markdown(f"""
        <div class="sqft-box">
            <div style="font-size:12px; color:#CBD5E0; text-transform:uppercase;">📐 Auto Calculated Area</div>
            <div class="sqft-highlight">{total_sqft:,.2f} Sq.ft</div>
            <div style="font-size:12px; color:#E2E8F0;">({per_sqft:,.2f} Sq.ft per slab)</div>
