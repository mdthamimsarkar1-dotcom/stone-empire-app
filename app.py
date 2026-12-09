import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime, timezone, timedelta
import re

st.set_page_config(
    page_title="Stone Empire Marketing Sdn Bhd | Inventory System",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

css_code = """
<style>
    .stApp { background-color: #F4F6F9; }
    .brand-header {
        background: linear-gradient(135deg, #0A192F 0%, #112240 100%);
        padding: 22px 20px; border-radius: 12px;
        border-bottom: 4px solid #D4AF37; text-align: center;
        margin-bottom: 20px; box-shadow: 0 4px 12px rgba(10, 25, 47, 0.15);
    }
    .brand-title { color: #D4AF37; font-size: 26px; font-weight: 800; margin: 0; }
    .brand-subtitle { color: #E6F1FF; font-size: 14px; margin-top: 6px; }
    .kpi-card {
        background: #FFFFFF; border-radius: 10px; padding: 16px 18px;
        border-left: 5px solid #0A192F; border: 1px solid #E2E8F0;
        box-shadow: 0 2px 6px rgba(0,0,0,0.05); margin-bottom: 10px;
    }
    .kpi-card-gold { border-left: 5px solid #D4AF37; }
    .kpi-card-danger { border-left: 5px solid #C53030; }
    .kpi-label { color: #4A5568; font-size: 13px; font-weight: 600; text-transform: uppercase; margin-bottom: 4px; }
    .kpi-value { color: #0A192F; font-size: 24px; font-weight: 800; margin: 0; }
    .sqft-box {
        background: linear-gradient(135deg, #0A192F 0%, #172A45 100%);
        color: #FFFFFF; padding: 14px 18px; border-radius: 10px;
        border: 1.5px solid #D4AF37; margin: 10px 0 16px 0; text-align: center;
    }
    .sqft-highlight { color: #D4AF37; font-size: 20px; font-weight: 800; }
    div.stButton > button:first-child {
        background: linear-gradient(135deg, #0A192F 0%, #112240 100%);
        color: #D4AF37; border: 1.5px solid #D4AF37; font-weight: 700;
        font-size: 16px; padding: 10px 24px; border-radius: 8px; width: 100%;
    }
    div.stButton > button:first-child:hover { background: #D4AF37; color: #0A192F; }
    .company-footer {
        text-align: center; padding: 18px 10px; margin-top: 35px;
        border-top: 2px solid #D4AF37; color: #0A192F; font-weight: 700;
        font-size: 14px; background-color: #FFFFFF; border-radius: 8px;
    }
    @media (max-width: 768px) {
        .brand-title { font-size: 20px; }
        .kpi-value { font-size: 20px; }
        .sqft-highlight { font-size: 17px; }
    }
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)

SHEET_NAME = "Stone_Empire_Database"
EXPECTED_HEADERS = (
    "Date & Time", "Category", "Slab Name", "Slab Size",
    "Entry Type", "Pieces", "Wastage (Sq.ft)", "Remarks"
)

@st.cache_resource
def get_gsheet_client():
    s1 = "https://googleapis.com" + "spreadsheets"
    s2 = "https://googleapis.com" + "drive"
    creds_dict = dict(st.secrets["gcp_service_account"])
    creds = Credentials.from_service_account_info(creds_dict, scopes=(s1, s2))
    return gspread.authorize(creds)

def get_worksheet():
    client = get_gsheet_client()
    return client.open(SHEET_NAME).sheet1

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
                df[col] = 0 if col in ("Pieces", "Wastage (Sq.ft)") else ""
        df["Slab Size"] = df["Slab Size"].astype(str).str.strip()
        df["Pieces"] = pd.to_numeric(df["Pieces"], errors="coerce").fillna(0)
        df["Wastage (Sq.ft)"] = pd.to_numeric(df["Wastage (Sq.ft)"], errors="coerce").fillna(0.0)
        return df
    except Exception as e:
        st.error(f"Database Connection Notice: {e}")
        return pd.DataFrame(columns=EXPECTED_HEADERS)

def calculate_sqft(size_str, pieces=1):
    if not size_str:
        return 0.0, 0.0
    numbers = re.findall(r"\d+(?:\.\d+)?", str(size_str))
    if len(numbers) >= 2:
        w_mm = float(numbers[0])
        h_mm = float(numbers[1])
        per_slab_sqft = (w_mm * h_mm) / 92903.04
        total_sqft = per_slab_sqft * float(pieces)
        return round(per_slab_sqft, 2), round(total_sqft, 2)
    return 0.0, 0.0

st.markdown(
    '<div class="brand-header">'
    '<div class="brand-title">🏛️ STONE EMPIRE MARKETING SDN BHD</div>'
    '<div class="brand-subtitle">Slab Inventory & CNC Cutting Wastage Management System</div>'
    '</div>',
    unsafe_allow_html=True
)

df = load_data()
kl_tz = timezone(timedelta(hours=8))
today_str = datetime.now(kl_tz).strftime("%Y-%m-%d")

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
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">📥 Total Stock In</div><div class="kpi-value">{int(total_in)} <span style="font-size:14px;color:#718096;">Pcs</span></div></div>', unsafe_allow_html=True)
with k2:
    st.markdown(f'<div class="kpi-card kpi-card-gold"><div class="kpi-label">📦 Net Stock Available</div><div class="kpi-value">{int(net_available)} <span style="font-size:14px;color:#718096;">Pcs</span></div></div>', unsafe_allow_html=True)
with k3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">🪚 Today CNC Cutting</div><div class="kpi-value">{int(today_cutting)} <span style="font-size:14px;color:#718096;">Pcs</span></div></div>', unsafe_allow_html=True)
with k4:
    st.markdown(f'<div class="kpi-card kpi-card-danger"><div class="kpi-label">⚠️ Total Wastage</div><div class="kpi-value">{total_wastage:,.2f} <span style="font-size:14px;color:#718096;">Sq.ft</span></div></div>', unsafe_allow_html=True)

left_col, right_col = st.columns((1, 1.4), gap="large")
with left_col:
    st.subheader("📝 Daily Stock & Cutting Entry")
    category = st.selectbox(
        "Stone Category",
        ("Marble", "Granite", "Quartz", "Sintered Stone", "Onyx", "Travertine", "Other")
    )
    slab_name = st.text_input("Slab Name / Code", placeholder="e.g. Volakas White / Calacatta Gold")
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        slab_size = st.text_input("Slab Size (mm)", value="2200x4000", placeholder="e.g. 2200x4000")
    with col_s2:
        pieces = st.number_input("Quantity (Pieces)", min_value=0, step=1, value=1)

    per_sqft, total_sqft = calculate_sqft(slab_size, pieces)
    if per_sqft > 0:
        st.markdown(
            f'<div class="sqft-box">'
            f'<div style="font-size:12px; color:#CBD5E0; text-transform:uppercase;">📐 Auto Calculated Area</div>'
            f'<div class="sqft-highlight">{total_sqft:,.2f} Sq.ft</div>'
            f'<div style="font-size:12px; color:#E2E8F0;">({per_sqft:,.2f} Sq.ft per slab)</div>'
            f'</div>',
            unsafe_allow_html=True
        )
    else:
        st.info("💡 Enter Slab Size as WidthxHeight (e.g. 2200x4000) to see auto Sq.ft.")

    col_e1, col_e2 = st.columns(2)
    with col_e1:
        entry_type = st.selectbox("Entry Type", ("Stock In", "Cutting", "Stock Out"))
    with col_e2:
        wastage_sqft = st.number_input("Cutting Wastage (Sq.ft)", min_value=0.0, step=0.5, value=0.0)

    remarks = st.text_input("Remarks / Project / Machine Info", placeholder="Optional notes...")

    if st.button("✅ SUBMIT ENTRY"):
        if not slab_name.strip():
            st.warning("⚠️ Please enter the Slab Name before submitting.")
        else:
            try:
                ws = get_worksheet()
                existing = ws.get_all_values()
                if not existing:
                    ws.append_row(list(EXPECTED_HEADERS))
                timestamp = datetime.now(kl_tz).strftime("%Y-%m-%d %I:%M %p")
                auto_note = f"{remarks.strip()} ({total_sqft} Sq.ft)".strip() if total_sqft > 0 else remarks.strip()
                new_row = list((
                    timestamp, category, slab_name.strip(), slab_size.strip(),
                    entry_type, int(pieces), float(wastage_sqft), auto_note
                ))
                ws.append_row(new_row)
                st.success(f"🎉 Saved! {slab_name} ({pieces} Pcs | {total_sqft} Sq.ft) recorded.")
                st.rerun()
            except Exception as e:
                st.error(f"Failed to save entry: {e}")

with right_col:
    st.subheader("📊 Boss Live Stock Summary")
    if not df.empty:
        summary_rows = list()
        grouped = df.groupby(list(("Category", "Slab Name", "Slab Size")), as_index=False)
        for (cat, s_name, s_size), group in grouped:
            s_in = group[group["Entry Type"] == "Stock In"]["Pieces"].sum()
            s_cut = group[group["Entry Type"] == "Cutting"]["Pieces"].sum()
            s_out = group[group["Entry Type"] == "Stock Out"]["Pieces"].sum()
            t_cut = group[
                (group["Entry Type"] == "Cutting") &
                (group["Date & Time"].astype(str).str.startswith(today_str))
            ]["Pieces"].sum()
            wastage = group["Wastage (Sq.ft)"].sum()
            net_bal = s_in - (s_cut + s_out)
            _, avail_sqft = calculate_sqft(s_size, max(net_bal, 0))
            summary_rows.append({
                "Category": cat,
                "Slab Name": s_name,
                "Slab Size": s_size,
                "Stock In": int(s_in),
                "Today Cutting": int(t_cut),
                "Stock Out": int(s_out),
                "Net Balance (Pcs)": int(net_bal),
                "Available (Sq.ft)": round(avail_sqft, 2),
                "Wastage (Sq.ft)": round(wastage, 2)
            })
        summary_df = pd.DataFrame(summary_rows)
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

        st.subheader("🕒 Recent Activity Log")
        st.dataframe(df.iloc[::-1].head(10), use_container_width=True, hide_index=True)
    else:
        st.info("No records found yet. Submit your first stock or cutting entry on the left.")

with st.sidebar:
    st.markdown("### 🏛️ Stone Empire Controls")
    st.markdown("---")
    st.markdown("#### 📥 Export Report")
    if not df.empty:
        csv_data = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download Full Report (CSV/Excel)",
            data=csv_data,
            file_name=f"Stone_Empire_Stock_Report_{today_str}.csv",
            mime="text/csv",
            use_container_width=True
        )
    else:
        st.caption("No data available to download.")

    st.markdown("---")
    st.markdown("#### 🔐 Admin Zone")
    admin_pin = st.text_input("Enter Admin PIN", type="password", placeholder="**")
    if admin_pin == "2026":
        st.success("Admin Verified")
        if st.button("🗑️ Clear All Database Records", use_container_width=True):
            try:
                ws = get_worksheet()
                ws.clear()
                ws.append_row(list(EXPECTED_HEADERS))
                st.success("All old records cleared!")
                st.rerun()
            except Exception as e:
                st.error(f"Error resetting sheet: {e}")
    elif admin_pin != "":
        st.error("Incorrect PIN")

st.markdown(
    '<div class="company-footer">Stone Empire Marketing Sdn Bhd | Slab Inventory & Cutting Wastage Management System</div>',
    unsafe_allow_html=True
)
