import streamlit as st
import pandas as pd
from datetime import datetime, timezone, timedelta
import json
import gspread
import re

# Page Configuration
st.set_page_config(page_title="Stone Empire Inventory", page_icon="🏛️", layout="wide")

# --- PREMIUM COLORFUL, BOLD & MOBILE-FRIENDLY STYLING ---
css_code = """
<style>
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}
.stDeployButton {display: none;}
[data-testid="stToolbar"] {visibility: hidden !important;}
[data-testid="stDecoration"] {display: none;}
[data-testid="stStatusWidget"] {visibility: hidden;}

.stApp { background-color: #EEF2F6; }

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

label, .stCheckbox label p, .stSelectbox label p, .stTextInput label p, .stNumberInput label p, .stRadio label p, .stDateInput label p {
    font-size: 15px !important;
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

.sqft-calc-box {
    background: linear-gradient(135deg, #0F2C59 0%, #1B427A 100%);
    color: #FFFFFF;
    padding: 12px 15px;
    border-radius: 10px;
    border-left: 5px solid #D4AF37;
    margin: 8px 0 14px 0;
    text-align: center;
}

.company-footer {
    background: linear-gradient(135deg, #0F2C59 0%, #1B427A 100%);
    color: #F3C623;
    text-align: center;
    padding: 15px 10px;
    border-radius: 10px;
    border-top: 4px solid #D4AF37;
    font-size: 15px;
    font-weight: 800;
    margin-top: 30px;
}
</style>
"""
st.markdown(css_code, unsafe_allow_html=True)

EXPECTED_HEADERS = (
    "Date & Time", "Category", "Slab Name", "Slab Size",
    "Entry Type", "Pieces", "Wastage (Sq.ft)", "Remarks"
)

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

# Auto Sq.ft Helper Function
def calc_sqft(size_text, qty=1):
    if not size_text:
        return 0.0, 0.0
    nums = re.findall(r"\d+(?:\.\d+)?", str(size_text))
    if len(nums) >= 2:
        w = float(nums[0])
        h = float(nums[1])
        one_slab = (w * h) / 92903.04
        total = one_slab * float(qty if qty > 0 else 1)
        return round(one_slab, 2), round(total, 2)
    return 0.0, 0.0

# Load existing data from Google Sheet safely
def load_data():
    raw = sheet.get_all_values()
    if not raw or len(raw) < 2:
        return pd.DataFrame(columns=EXPECTED_HEADERS)
    headers = [str(h).strip() for h in raw[0]]
    df_temp = pd.DataFrame(raw[1:], columns=headers)
    df_temp = df_temp.loc[:, ~df_temp.columns.duplicated()]
    for col in EXPECTED_HEADERS:
        if col not in df_temp.columns:
            df_temp[col] = 0 if col in ("Pieces", "Wastage (Sq.ft)") else ""
    df_temp["Slab Size"] = df_temp["Slab Size"].astype(str).str.strip()
    df_temp["Pieces"] = pd.to_numeric(df_temp["Pieces"], errors="coerce").fillna(0)
    df_temp["Wastage (Sq.ft)"] = pd.to_numeric(df_temp["Wastage (Sq.ft)"], errors="coerce").fillna(0.0)
    return df_temp

df = load_data()
kl_tz = timezone(timedelta(hours=8))
now_kl = datetime.now(kl_tz)

# --- CUSTOM COLORFUL BANNER ---
st.markdown("""
    <div class="company-banner">
        <h1>🏛️ STONE EMPIRE MARKETING SDN BHD</h1>
        <p>Slab Inventory & Cutting Wastage Management System</p>
    </div>
""", unsafe_allow_html=True)

col1, col2 = st.columns((1.1, 1.6))
# --- LEFT COLUMN: WORKER ENTRY FORM ---
with col1:
    st.subheader("👷 Worker Entry Form")
    
    # Live Quick Sq.ft Calculator (Instant Preview before submitting)
    with st.expander("📐 Instant Slab Sq.ft Calculator (Click to Check Size)", expanded=True):
        qc1, qc2 = st.columns(2)
        quick_size = qc1.text_input("Size (mm):", value="2200x4000", key="q_size")
        quick_qty = qc2.number_input("Pieces:", min_value=1, step=1, value=1, key="q_qty")
        one_sq, tot_sq = calc_sqft(quick_size, quick_qty)
        if one_sq > 0:
            st.markdown(
                f'<div class="sqft-calc-box">'
                f'<span style="font-size:13px; color:#E2E8F0;">AUTO CALCULATED AREA:</span><br>'
                f'<span style="font-size:20px; font-weight:900; color:#F3C623;">{tot_sq:,.2f} Sq.ft</span> '
                f'<span style="font-size:13px; color:#FFFFFF;">({one_sq:,.2f} Sq.ft / slab)</span>'
                f'</div>',
                unsafe_allow_html=True
            )

    with st.form("stock_entry_form", clear_on_submit=True):
        category = st.selectbox(
            "1. Material Category:",
            ("Marble", "Neolith", "Genesis", "Granite", "Quartz", "Sintered Stone", "Onyx")
        )
        slab_name = st.text_input("2. Slab Name / Code (Optional - e.g., Volakas, Grigio Monty):")
        
        st.markdown("<p style='color:#B45309; font-weight:900; font-size:16px; margin-top:10px;'>3. Fill Any Entry Type, Pieces & Slab Size:</p>", unsafe_allow_html=True)
        st.divider()
        
        # 1. Stock In
        c1, c2 = st.columns((1.3, 1))
        chk_in = c1.checkbox("📥 Stock In (New Arrival)")
        pcs_in = c2.number_input("In Pcs:", min_value=0, step=1, key="in_pcs")
        size_in = st.text_input("Slab Size for Stock In (e.g. 2200x4000):", key="size_in")
        st.divider()
            
        # 2. Stock Available
        c3, c4 = st.columns((1.3, 1))
        chk_avail = c3.checkbox("📦 Stock Available")
        pcs_avail = c4.number_input("Avail Pcs:", min_value=0, step=1, key="avail_pcs")
        size_avail = st.text_input("Slab Size for Available (e.g. 2200x4000):", key="size_avail")
        st.divider()
            
        # 3. Today Slabs Cutting
        c5, c6 = st.columns((1.3, 1))
        chk_today = c5.checkbox("🪚 Today Slabs Cutting")
        pcs_today = c6.number_input("Today Cut Pcs:", min_value=0, step=1, key="today_pcs")
        size_today = st.text_input("Slab Size for Today Cutting (e.g. 2200x4000):", key="size_today")
        st.divider()
            
        # 4. Stock Out (Cutting)
        c7, c8 = st.columns((1.3, 1))
        chk_out = c7.checkbox("📤 Stock Out (Cutting)")
        pcs_out = c8.number_input("Out Pcs:", min_value=0, step=1, key="out_pcs")
        size_out = st.text_input("Slab Size for Stock Out (e.g. 2200x4000):", key="size_out")
        st.divider()
            
        wastage = st.number_input("♻️ Cutting Wastage (Sq.ft):", min_value=0.0, step=0.5)
        remarks = st.text_input("📝 Project / Remarks (Optional):")
        
        submitted = st.form_submit_button("✅ SUBMIT ENTRY TO DATABASE", use_container_width=True)

        if submitted:
            entry_time = datetime.now(kl_tz).strftime("%Y-%m-%d %H:%M")
            clean_name = slab_name.strip().title() if slab_name.strip() else "General Slab"
            rows_to_append = list()
            
            # Ensure headers exist in Google Sheet
            if not sheet.get_all_values():
                sheet.append_row(list(EXPECTED_HEADERS))

            if chk_in or pcs_in > 0 or size_in.strip():
                s_in = size_in.strip() if size_in.strip() else "Standard"
                _, sq_in = calc_sqft(s_in, pcs_in)
                note_in = f"{remarks} ({sq_in} Sq.ft)".strip() if sq_in > 0 else remarks
                rows_to_append.append(list((entry_time, category, clean_name, s_in, "Stock In (New Arrival)", int(pcs_in), 0.0, note_in)))
                
            if chk_avail or pcs_avail > 0 or size_avail.strip():
                s_av = size_avail.strip() if size_avail.strip() else "Standard"
                _, sq_av = calc_sqft(s_av, pcs_avail)
                note_av = f"{remarks} ({sq_av} Sq.ft)".strip() if sq_av > 0 else remarks
                rows_to_append.append(list((entry_time, category, clean_name, s_av, "Stock Available", int(pcs_avail), 0.0, note_av)))
                
            if chk_today or pcs_today > 0 or size_today.strip():
                s_td = size_today.strip() if size_today.strip() else "Standard"
                _, sq_td = calc_sqft(s_td, pcs_today)
                note_td = f"{remarks} ({sq_td} Sq.ft)".strip() if sq_td > 0 else remarks
                rows_to_append.append(list((entry_time, category, clean_name, s_td, "Today Slabs Cutting", int(pcs_today), float(wastage), note_td)))
                
            if chk_out or pcs_out > 0 or size_out.strip():
                s_ot = size_out.strip() if size_out.strip() else "Standard"
                _, sq_ot = calc_sqft(s_ot, pcs_out)
                note_ot = f"{remarks} ({sq_ot} Sq.ft)".strip() if sq_ot > 0 else remarks
                w_val = 0.0 if (chk_today or pcs_today > 0) else float(wastage)
                rows_to_append.append(list((entry_time, category, clean_name, s_ot, "Stock Out (Cutting)", int(pcs_out), w_val, note_ot)))

            # If user only filled Slab Name, Wastage, or Remarks without ticking any box
            if not rows_to_append:
                rows_to_append.append(list((entry_time, category, clean_name, "Standard", "General Entry", 0, float(wastage), remarks)))

            for r in rows_to_append:
                sheet.append_row(r)
            st.success("✅ Entry Saved to Google Sheet!")
            st.rerun()

# --- RIGHT COLUMN: BOSS LIVE DASHBOARD, FILTER & DOWNLOAD ---
with col2:
    st.subheader("📊 Boss Live Stock Summary")
    
    # Date Filter (All, Day, Week, Month, Year, Custom Date)
    filter_option = st.selectbox(
        "📅 Filter Report By Period:",
        ("All Time", "Today (Daily)", "This Week (7 Days)", "This Month (Monthly)", "This Year (Yearly)", "Custom Date")
    )
    
    filtered_df = df.copy()
    if not filtered_df.empty:
        filtered_df["Parsed_Date"] = pd.to_datetime(filtered_df["Date & Time"], errors="coerce")
        today_date = now_kl.date()
        
        if filter_option == "Today (Daily)":
            filtered_df = filtered_df[filtered_df["Parsed_Date"].dt.date == today_date]
        elif filter_option == "This Week (7 Days)":
            week_ago = today_date - timedelta(days=7)
            filtered_df = filtered_df[filtered_df["Parsed_Date"].dt.date >= week_ago]
        elif filter_option == "This Month (Monthly)":
            filtered_df = filtered_df[
                (filtered_df["Parsed_Date"].dt.year == today_date.year) &
                (filtered_df["Parsed_Date"].dt.month == today_date.month)
            ]
        elif filter_option == "This Year (Yearly)":
            filtered_df = filtered_df[filtered_df["Parsed_Date"].dt.year == today_date.year]
        elif filter_option == "Custom Date":
            selected_date = st.date_input("Select Specific Date:", value=today_date)
            filtered_df = filtered_df[filtered_df["Parsed_Date"].dt.date == selected_date]
            
        if "Parsed_Date" in filtered_df.columns:
            filtered_df = filtered_df.drop(columns=["Parsed_Date"])

    if not filtered_df.empty:
        summary_list = list()
        grouped = filtered_df.groupby(list(("Category", "Slab Name", "Slab Size")), as_index=False)
        for (cat, s_name, s_size), grp in grouped:
            s_in = grp[grp["Entry Type"] == "Stock In (New Arrival)"]["Pieces"].sum()
            s_av = grp[grp["Entry Type"] == "Stock Available"]["Pieces"].sum()
            s_td = grp[grp["Entry Type"] == "Today Slabs Cutting"]["Pieces"].sum()
            s_ot = grp[grp["Entry Type"] == "Stock Out (Cutting)"]["Pieces"].sum()
            w_sum = grp["Wastage (Sq.ft)"].sum()
            net_bal = (s_in + s_av) - (s_td + s_ot)
            _, avail_sqft = calc_sqft(s_size, max(net_bal, 0))
            
            summary_list.append({
                "Category": cat,
                "Slab Name": s_name,
                "Slab Size": s_size,
                "Stock In": int(s_in),
                "Stock Avail": int(s_av),
                "Today Cut": int(s_td),
                "Stock Out": int(s_ot),
                "Net Balance": int(net_bal),
                "Balance (Sq.ft)": round(avail_sqft, 2),
                "Wastage (Sq.ft)": round(w_sum, 2)
            })
        st.dataframe(pd.DataFrame(summary_list), use_container_width=True, hide_index=True)

        st.subheader("📋 Detailed Records Log")
        st.dataframe(filtered_df.iloc[::-1], use_container_width=True, hide_index=True)

        # Download Button for Selected Period
        csv_export = filtered_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"📥 DOWNLOAD REPORT ({filter_option.upper()})",
            data=csv_export,
            file_name=f"Stone_Empire_{filter_option.replace(' ', '')}{now_kl.strftime('%Y-%m-%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )
    else:
        st.info("No records found for the selected time period.")

    st.divider()
    # One-Click Admin Reset (Clears data & keeps headers ready for new entries)
    with st.expander("🔐 Admin Controls (Reset Database)"):
        pin_input = st.text_input("Enter Admin PIN:", type="password", placeholder="Enter PIN")
        if pin_input == "2026":
            if st.button("🗑️ DELETE ALL DATA & START FRESH", use_container_width=True):
                sheet.clear()
                sheet.append_row(list(EXPECTED_HEADERS))
                st.success("✅ All old data deleted! Ready for fresh entries.")
