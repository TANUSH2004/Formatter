import streamlit as st
import pandas as pd
import os

from utils.common import parse_scuc_mapping_excel_from_local
from formatters import sras_formatter, scuc_formatter, mbas_formatter, tras_formatter, bill_formatter, total_formatter  


st.set_page_config(layout="wide")
st.title("📊 Unified Energy Charges Formatter")

uploaded_file = st.file_uploader("Upload Excel File", type=["xlsx"])

LOCAL_MAPPING_FILE_NAME = "Inputforscuc.xlsx"
mapping_dict = {}

# Load the mapping file
if os.path.exists(LOCAL_MAPPING_FILE_NAME):
    try:
        mapping_df = parse_scuc_mapping_excel_from_local(LOCAL_MAPPING_FILE_NAME)
        if 'SCUC Generator' in mapping_df.columns and 'Owner Name' in mapping_df.columns:
            mapping_dict = mapping_df.set_index('SCUC Generator')['Owner Name'].to_dict()
            st.sidebar.success("✅ Mapping loaded successfully")
        else:
            st.sidebar.warning("⚠️ Mapping file found but required columns missing.")
    except Exception as e:
        st.sidebar.error(f"⚠️ Error loading mapping: {e}")
else:
    st.sidebar.warning("⚠️ 'Inputforscuc.xlsx' not found.")

if uploaded_file:
    try:
        sheets = pd.read_excel(uploaded_file, sheet_name=None, header=None, engine="openpyxl")
        selected_sheet = st.selectbox("Select Sheet", list(sheets.keys()))
        formatter_type = st.selectbox("Select Formatter Type", [
            "SRAS Formatter", "SCUC Formatter", "MBAS Formatter", "TRAS Formatter" , "Total Formatter" , "Dev Bill Formatter" 
        ])

        if selected_sheet and formatter_type:
            df_raw = sheets[selected_sheet]

            if formatter_type == "SRAS Formatter":
                sras_formatter.render(df_raw, mapping_dict)

            elif formatter_type == "SCUC Formatter":
                scuc_formatter.render(df_raw, mapping_dict)

            elif formatter_type == "MBAS Formatter":
                mbas_formatter.render(df_raw, mapping_dict)

            elif formatter_type == "TRAS Formatter":
                tras_formatter.render(df_raw, mapping_dict)
            elif formatter_type == "Total Formatter":
                total_formatter.render(df_raw, mapping_dict)  
            elif formatter_type == "Dev Bill Formatter":   # 👈 Call the new formatter
                bill_formatter.render(df_raw, mapping_dict)     

               
                

    except Exception as e:
        st.error(f"❌ Error processing file: {e}")
else:
    st.info("Upload an Excel file to continue.")
