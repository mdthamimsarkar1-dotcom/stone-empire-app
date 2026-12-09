import streamlit as st
import pandas as pd
from datetime import datetime
import json
import gspread

# Page Configuration
st.set_page_config(page_title="Stone Empire Inventory", page_icon="🏛️", layout="wide")

# --- PREMIUM COLORFUL, BOLD & MOBILE-FRIENDLY STYLING ---
st.markdown("""
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .stDeployButton {display: none;}
    [data-testid="stToolbar"] {visibility: hidden !important;}
    [data-testid="stDecoration"] {display: none;}
    [data-testid="stStatusWidget"] {visibility: hidden;}

    .stApp {
        background-color: #EEF2F6;
    }

    .company-banner {
        background: linear-gradient(135deg, #0F2C59 0%, #1B427A 100%);
        padding: 18px 15px;
        border-radius: 12px;
        border-bottom: 5px solid #D4AF37;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        margin-bottom: 18px;
        text-align: center;
    }
    .company-banner h1 {
        color: #FFFFFF !important;
        font-size: clamp(20px, 4vw, 32px) !important;
        font-weight: 900 !important;
        letter-spacing: 0.5px;
        margin: 0 !important;
        line-height: 1.3 !important;
    }
    .company-banner p {
        color: #F3C623 !important;
        font-size: clamp(14px, 2.5vw, 18px) !important;
        font-weight: 700 !important;
        margin: 6px 0 0 0 !important;
    }

    h2, h3 {
        color: #0F2C59 !important;
        font-weight: 800 !important;
        border-left: 5px solid #D4AF37;
        padding-left: 10px;
        font-size: clamp(18px, 3vw, 24px) !important;
    }

    label, .stCheckbox label p, .stSelectbox label p, .stTextInput label p, .stNumberInput label p {
        font-size: 16px !important;
        font-weight: 800 !important;
        color: #0F2C59 !important;
    }

    input[type="text"], input[type="number"], input[type="password"] {
        font-size: 16px !important;
        font-weight: 700 !important;
        color: #111827 !important;
        background-color: #FFFFFF !important;
        border: 2px solid #CBD5E1 !important;
        border-radius: 8px !important;
    }

    div.stButton > button, div[data-testid="stFormSubmitButton"] > button, div.stDownloadButton > button {
        background: linear-gradient(90deg, #059669 0%, #10B981 100%) !important;
        color: #FFFFFF !important;
        font-size: 16px !important;
        font-weight: 900 !important;
        padding: 12px 18px !important;
        border-radius: 10px !important;
        border: none !important;
        box-shadow: 0 4px 10px rgba(5, 150, 105, 0.3) !important;
        transition: 0.3s;
    }
    div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover, div.stDownloadButton > button:hover {
        background: linear-gradient(90deg, #047857 0%, #059669 100%) !important;
        transform: translateY(-1px);
    }

    [data-testid="stForm"] {
        background-color: #FFFFFF;
        padding: 18px;
        border-radius: 12px;
        border-top: 4px solid #0F2C59;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
    }
    </style>
""", unsafe_allow_html=True)

# --- CONNECT TO GOOGLE SHEETS ---
@st.cache_resource
def get_worksheet():
    creds_dict = json.loads(st.secrets["gcp_service_account"])
    client = gspread.service_account_from_dict(creds_dict)
    sheet = client.open("Stone_Empire_Database").sheet1
    return sheet

try:
    sheet = get_worksheet()
except Exception as e:
    st.error(f"⚠️ Google Sheet Connection Error: {e}")
    st.stop()

# Load existing data from Google Sheet
def load_data():
    records = sheet.get_all_records()
    if records:
        return pd.DataFrame(records)
    else:
        return pd.DataFrame(columns=[
            "Date & Time", "Category", "Slab Name", "Slab Size", "Entry Type", "Pieces", "Wastage (Sq.ft)", "Remarks"
        ])

df = load_data()

# --- CUSTOM COLORFUL BANNER ---
st.markdown("""
    <div class="company-banner">
        <h1>🏛️ STONE EMPIRE MARKETING SDN BHD</h1>
        <p>Slab Inventory & Cutting Wastage Management System</p>
    </div>
""", unsafe_allow_html=True)

col1, col2 = st.columns([1.1, 1.6])

# --- LEFT COLUMN: WORKER ENTRY FORM ---
with col1:
    st.subheader("👷 Worker Entry Form")
    with st.form("stock_entry_form", clear_on_submit=True):
        category = st.selectbox(
            "1. Material Category:", 
            ["Marble", "Neolith", "Genesis", "Granite", "Quartz"]
        )
        slab_name = st.text_input("2. Slab Name / Code (e.g., Volakas, Grigio Monty):")
        
        st.markdown("<p style='color:#B45309; font-weight:900; font-size:16px; margin-top:10px;'>3. Select Entry Type, Pieces & Slab Size:</p>", unsafe_allow_html=True)
        st.divider()
        
        # 1. Stock In
        c1, c2 = st.columns([1.3, 1])
        with c1:
            chk_in = st.checkbox("📥 Stock In (New Arrival)")
        with c2:
            pcs_in = st.number_input("In Pcs:", min_value=0, step=1, key="in_pcs")
        size_in = st.text_input(" Slab Size for Stock In ( 2200x4000):", key="size_in")
        st.divider()
            
        # 2. Stock Available
        c3, c4 = st.columns([1.3, 1])
        with c3:
            chk_avail = st.checkbox("📦 Stock Available")
        with c4:
            pcs_avail = st.number_input("Avail Pcs:", min_value=0, step=1, key="avail_pcs")
        size_avail = st.text_input(" Slab Size for Available ( 2200x4000):", key="size_avail")
        st.divider()
            
        # 3. Today Slabs Cutting
        c5, c6 = st.columns([1.3, 1])
        with c5:
            chk_today = st.checkbox(" Today Slabs Cutting")
        with c6:
            pcs_today = st.number_input("Today Cut Pcs:", min_value=0, step=1, key="today_pcs")
        size_today = st.text_input(" Slab Size for Today Cutting (2200x4000):", key="size_today")
        st.divider()
            
        # 4. Stock Out (Cutting)
        c7, c8 = st.columns([1.3, 1])
        with c7:
            chk_out = st.checkbox("📤 Stock Out (Cutting)")
        with c8:
            pcs_out = st.number_input("Out Pcs:", min_value=0, step=1, key="out_pcs")
        size_out = st.text_input(" Slab Size for Stock Out (2200x4000):", key="size_out")
        st.divider()
            
        wastage = st.number_input("♻️ Cutting Wastage (Sq.ft):", min_value=0.0, step=0.5)
        remarks = st.text_input("📝 Project / Remarks (Optional):")
        
        submitted = st.form_submit_button("✅ SUBMIT ENTRY TO DATABASE", use_container_width=True)

        if submitted:
            if slab_name.strip() == "":
                st.error("⚠️ Please enter the Slab Name!")
            elif not (chk_in or chk_avail or chk_today or chk_out):
                st.error("⚠️ Please tick at least one Entry Type box!")
            else:
                entry_time = datetime.now().strftime("%Y-%m-%d %H:%M")
                clean_name = slab_name.strip().title()
                rows_to_append = []
                
                if chk_in:
                    s_in = size_in.strip() if size_in.strip() else "Standard"
                    rows_to_append.append([entry_time, category, clean_name, s_in, "Stock In (New Arrival)", int(pcs_in), 0.0, remarks])
                if chk_avail:
                    s_av = size_avail.strip() if size_avail.strip() else "Standard"
                    rows_to_append.append([entry_time, category, clean_name, s_av, "Stock Available", int(pcs_avail), 0.0, remarks])
                if chk_today:
                    s_td = size_today.strip() if size_today.strip() else "Standard"
                    rows_to_append.append([entry_time, category, clean_name, s_td, "Today Slabs Cutting", int(pcs_today), float(wastage), remarks])
                if chk_out:
                    s_ot = size_out.strip() if size_out.strip() else "Standard"
                    w_val = 0.0 if chk_today else float(wastage)
                    rows_to_append.append([entry_time, category, clean_name, s_ot, "Stock Out (Cutting)", int(pcs_out), w_val, remarks])
                
                for r in rows_to_append:
                    sheet.append_row(r)
                    
                st.success(f"✅ Permanently Saved to Google Sheets for {clean_name}!")
                st.rerun()

# --- RIGHT COLUMN: BOSS LIVE DASHBOARD ---
with col2:
    st.subheader("📊 Boss Live Stock Summary")
    
    if not df.empty:
        if "Slab Size" not in df.columns:
            df["Slab Size"] = "Standard"
        df["Slab Size"] = df["Slab Size"].replace("", "Standard").fillna("Standard")
        df.columns = df.columns.astype(str).str.strip()
        df = df.loc[:, ~df.columns.duplicated()]
        if "Pieces" not in df.columns:
            df["Pieces"] = 0
        if "Wastage (Sq.ft)" not in df.columns:
            df["Wastage (Sq.ft)"] = 0
        df["Pieces"] = pd.to_numeric(df["Pieces"], errors="coerce").fillna(0)
        df["Wastage (Sq.ft)"] = pd.to_numeric(df["Wastage (Sq.ft)"], errors="coerce").fillna(0.0)
        
        group_cols = ["Category", "Slab Name", "Slab Size"]
        
        stock_in = df[df["Entry Type"] == "Stock In (New Arrival)"].groupby(group_cols)["Pieces"].sum()
        stock_avail_log = df[df["Entry Type"] == "Stock Available"].groupby(group_cols)["Pieces"].sum()
        today_cutting = df[df["Entry Type"] == "Today Slabs Cutting"].groupby(group_cols)["Pieces"].sum()
        stock_out = df[df["Entry Type"] == "Stock Out (Cutting)"].groupby(group_cols)["Pieces"].sum()
        total_wastage = df.groupby(group_cols)["Wastage (Sq.ft)"].sum()
        
        summary = pd.DataFrame({
            "Stock In": stock_in,
            "Stock Available (Checked)": stock_avail_log,
            "Today Cutting": today_cutting,
            "Stock Out (Cutting)": stock_out,
            "Wastage (Sq.ft)": total_wastage
        }).fillna(0)
        
        summary["Net Balance (In - Out)"] = summary["Stock In"] - summary["Stock Out (Cutting)"]
        summary = summary.reset_index()
        
        st.dataframe(summary, use_container_width=True, hide_index=True)
        
        # --- 1-CLICK EXCEL/CSV DOWNLOAD BUTTON ---
