import streamlit as st
import pandas as pd
from datetime import datetime
import os

# Page Configuration
st.set_page_config(page_title="Stone Empire Inventory", page_icon="🏛️", layout="wide")

DATA_FILE = "stone_empire_stock.csv"

def load_data():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE)
    else:
        return pd.DataFrame(columns=[
            "Date & Time", "Category", "Slab Name", "Entry Type", "Pieces", "Wastage (Sq.ft)", "Remarks"
        ])

df = load_data()

# App Header
st.title("🏛️ Stone Empire Marketing Sdn Bhd")
st.markdown("### Slab Inventory & Cutting Wastage Management System")
st.divider()

col1, col2 = st.columns([1, 1.6])

# --- LEFT COLUMN: WORKER ENTRY FORM ---
with col1:
    st.subheader("👷 Worker Entry Form")
    with st.form("stock_entry_form", clear_on_submit=True):
        category = st.selectbox(
            "Material Category:", 
            ["Marble", "Neolith", "Genesis", "Granite", "Quartz"]
        )
        slab_name = st.text_input("Slab Name / Code (e.g., Volakas, Grigio Monty):")
        
        st.markdown("*Select Entry Type (Tick one, multiple, or all):*")
        
        # 4 Checkboxes with individual piece inputs
        c1, c2 = st.columns([1.3, 1])
        with c1:
            chk_in = st.checkbox("Stock In (New Arrival)")
        with c2:
            pcs_in = st.number_input("In Pcs:", min_value=0, step=1, key="in_pcs")
            
        c3, c4 = st.columns([1.3, 1])
        with c3:
            chk_avail = st.checkbox("Stock Available")
        with c4:
            pcs_avail = st.number_input("Avail Pcs:", min_value=0, step=1, key="avail_pcs")
            
        c5, c6 = st.columns([1.3, 1])
        with c5:
            chk_today = st.checkbox("Today Slabs Cutting")
        with c6:
            pcs_today = st.number_input("Today Cut Pcs:", min_value=0, step=1, key="today_pcs")
            
        c7, c8 = st.columns([1.3, 1])
        with c7:
            chk_out = st.checkbox("Stock Out (Cutting)")
        with c8:
            pcs_out = st.number_input("Out Pcs:", min_value=0, step=1, key="out_pcs")
            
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
                new_rows = []
                
                # Add rows for whichever boxes are ticked
                if chk_in:
                    new_rows.append({"Date & Time": entry_time, "Category": category, "Slab Name": clean_name, "Entry Type": "Stock In (New Arrival)", "Pieces": pcs_in, "Wastage (Sq.ft)": 0.0, "Remarks": remarks})
                if chk_avail:
                    new_rows.append({"Date & Time": entry_time, "Category": category, "Slab Name": clean_name, "Entry Type": "Stock Available", "Pieces": pcs_avail, "Wastage (Sq.ft)": 0.0, "Remarks": remarks})
                if chk_today:
                    new_rows.append({"Date & Time": entry_time, "Category": category, "Slab Name": clean_name, "Entry Type": "Today Slabs Cutting", "Pieces": pcs_today, "Wastage (Sq.ft)": wastage, "Remarks": remarks})
                if chk_out:
                    # Attach wastage to Stock Out only if Today Cutting wasn't also ticked (to avoid double counting)
                    w_val = 0.0 if chk_today else wastage
                    new_rows.append({"Date & Time": entry_time, "Category": category, "Slab Name": clean_name, "Entry Type": "Stock Out (Cutting)", "Pieces": pcs_out, "Wastage (Sq.ft)": w_val, "Remarks": remarks})
                
                df = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
                df.to_csv(DATA_FILE, index=False)
                st.success(f"✅ Saved entries for {clean_name}!")
                st.rerun()

# --- RIGHT COLUMN: BOSS LIVE DASHBOARD ---
with col2:
    st.subheader("📊 Boss Live Stock Summary")
    
    if not df.empty:
        type_col = "Entry Type" if "Entry Type" in df.columns else "Action"
        
        stock_in = df[df[type_col] == "Stock In (New Arrival)"].groupby(["Category", "Slab Name"])["Pieces"].sum()
        stock_avail_log = df[df[type_col] == "Stock Available"].groupby(["Category", "Slab Name"])["Pieces"].sum()
        today_cutting = df[df[type_col] == "Today Slabs Cutting"].groupby(["Category", "Slab Name"])["Pieces"].sum()
        stock_out = df[df[type_col] == "Stock Out (Cutting)"].groupby(["Category", "Slab Name"])["Pieces"].sum()
        total_wastage = df.groupby(["Category", "Slab Name"])["Wastage (Sq.ft)"].sum()
        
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
        
        # --- EDIT / DELETE WRONG ENTRIES ---
        st.divider()
        st.markdown("#### ✏️ Edit or Delete Entries (Click cell to fix mistakes)")
        edited_df = st.data_editor(df, num_rows="dynamic", use_container_width=True, key="editor")
        
        if st.button("💾 Save Corrections"):
            edited_df.to_csv(DATA_FILE, index=False)
            st.success("✅ Corrections saved and stock updated!")
            st.rerun()
    else:
        st.info("No records yet. Add an entry from the left form to see live stock calculations!")