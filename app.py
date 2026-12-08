import streamlit as st
import pandas as pd
from datetime import datetime
import json
import gspread

# Page Configuration
st.set_page_config(page_title="Stone Empire Inventory", page_icon="🏛️", layout="wide")

# Hide Streamlit Branding for Clean Look
st.markdown("""
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .stDeployButton {display: none;}
    [data-testid="stToolbar"] {visibility: hidden !important;}
    [data-testid="stDecoration"] {display: none;}
    [data-testid="stStatusWidget"] {visibility: hidden;}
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

# App Header
st.title("🏛️ Stone Empire Marketing Sdn Bhd")
st.markdown("### Slab Inventory & Cutting Wastage Management System")
st.divider()

col1, col2 = st.columns([1.1, 1.6])

# --- LEFT COLUMN: WORKER ENTRY FORM ---
with col1:
    st.subheader("👷 Worker Entry Form")
    with st.form("stock_entry_form", clear_on_submit=True):
        category = st.selectbox(
            "Material Category:", 
            ["Marble", "Neolith", "Genesis", "Granite", "Quartz"]
        )
        slab_name = st.text_input("Slab Name / Code (e.g., Volakas, Grigio Monty):")
        
        st.markdown("*Select Entry Type, Pieces & Slab Size:*")
        st.divider()
        
        # 1. Stock In
        c1, c2 = st.columns([1.3, 1])
        with c1:
            chk_in = st.checkbox("Stock In (New Arrival)")
        with c2:
            pcs_in = st.number_input("In Pcs:", min_value=0, step=1, key="in_pcs")
        size_in = st.text_input("Slab Size for Stock In (e.g., 10x5 ft):", key="size_in")
        st.divider()
            
        # 2. Stock Available
        c3, c4 = st.columns([1.3, 1])
        with c3:
            chk_avail = st.checkbox("Stock Available")
        with c4:
            pcs_avail = st.number_input("Avail Pcs:", min_value=0, step=1, key="avail_pcs")
        size_avail = st.text_input("Slab Size for Available (e.g., 10x5 ft):", key="size_avail")
        st.divider()
            
        # 3. Today Slabs Cutting
        c5, c6 = st.columns([1.3, 1])
        with c5:
            chk_today = st.checkbox("Today Slabs Cutting")
        with c6:
            pcs_today = st.number_input("Today Cut Pcs:", min_value=0, step=1, key="today_pcs")
        size_today = st.text_input("Slab Size for Today Cutting (e.g., 10x5 ft):", key="size_today")
        st.divider()
            
        # 4. Stock Out (Cutting)
        c7, c8 = st.columns([1.3, 1])
        with c7:
            chk_out = st.checkbox("Stock Out (Cutting)")
        with c8:
            pcs_out = st.number_input("Out Pcs:", min_value=0, step=1, key="out_pcs")
        size_out = st.text_input("Slab Size for Stock Out (e.g., 10x5 ft):", key="size_out")
        st.divider()
            
        wastage = st.number_input("Cutting Wastage (Sq.ft):", min_value=0.0, step=0.5)
        remarks = st.text_input("Project / Remarks (Optional):")
        
        submitted = st.form_submit_button("✅ Submit Entry", use_container_width=True)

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
        
        # --- LOCKED ADMIN EDIT / DELETE SECTION ---
        st.divider()
        st.markdown("#### 🔒 Admin Zone: Edit or Delete Entries")
        admin_pin = st.text_input("Enter Admin PIN to Unlock:", type="password", placeholder="**")
        
        if admin_pin == "2026":
            st.success("🔓 Admin Mode Unlocked")
            edited_df = st.data_editor(df, num_rows="dynamic", use_container_width=True, key="editor")
            
            if st.button("💾 Save Corrections"):
                sheet.clear()
                headers = ["Date & Time", "Category", "Slab Name", "Slab Size", "Entry Type", "Pieces", "Wastage (Sq.ft)", "Remarks"]
                sheet.append_row(headers)
                if not edited_df.empty:
                    edited_df = edited_df.fillna("")
                    sheet.append_rows(edited_df.values.tolist())
                st.success("✅ Google Sheet updated!")
                st.rerun()
        elif admin_pin != "":
            st.error("❌ Incorrect Admin PIN!")
    else:
        st.info("No records yet in Google Sheets. Add an entry from the left form!")
