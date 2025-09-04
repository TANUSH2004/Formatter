import streamlit as st
import pandas as pd
from io import BytesIO
from utils.common import set_dataframe_headers

def render(df_raw, _):
    st.header("⚡ SRAS Charges Formatter (Table 1)")
    st.markdown("Processing data for **SRAS** (Table 1)...")

    expected_keywords = ['Owner Name', 'Total Charges (Rs)', 'SRAS Provider Name']
    df, header_row = set_dataframe_headers(df_raw, expected_keywords)
    st.success(f"Header detected at row: {header_row}")
    st.dataframe(df.head())

    required_columns = ['Owner Name', 'Total Charges (Rs)']
    for col in required_columns:
        if col not in df.columns:
            st.error(f"Required column '{col}' not found.")
            return

    df['Owner Name'] = df['Owner Name'].ffill()
    df_clean = df.dropna(subset=['Total Charges (Rs)'])
    df_clean['Total Charges (Rs)'] = pd.to_numeric(df_clean['Total Charges (Rs)'], errors='coerce')
    df_clean = df_clean.dropna(subset=['Total Charges (Rs)'])

    summary = df_clean.groupby('Owner Name', as_index=False)['Total Charges (Rs)'].sum()
    summary.rename(columns={'Owner Name': 'Entity'}, inplace=True)

    # ✅ Remove ':' from entity names
    summary["Entity"] = summary["Entity"].astype(str).str.replace(":-", "", regex=False).str.strip()

    # ✅ Add Payable/Receivable column
    summary['Payable/Receivable'] = summary['Total Charges (Rs)'].apply(
        lambda x: 'Receivable' if x >= 0 else 'Payable'
    )

    # ✅ Always show absolute values
    summary["Total Charges (Rs)"] = summary["Total Charges (Rs)"].abs()

    st.subheader("📄 Generated SRAS Output")
    st.dataframe(summary)

    # ✅ Exclude total row from Excel (if user adds manually)
    export_df = summary[summary["Entity"].str.lower() != "total"]

    output_buffer = BytesIO()
    export_df.to_csv(output_buffer, index=False, encoding="utf-8-sig")
    output_buffer.seek(0)

    downloaded=st.download_button("📥 Download SRAS Output", output_buffer, file_name="sras.csv",
                       mime="text/csv")
   # Save results in session state for comparison
       # ✅ Save signed summary to session for Total Formatter comparison
    if "SESSION_RESULTS" not in st.session_state:
        st.session_state["SESSION_RESULTS"] = {}

    signed_summary = summary.copy()
    signed_summary["Signed Charges"] = signed_summary.apply(
        lambda row: row["Total Charges (Rs)"] if row["Payable/Receivable"] == "Receivable" else -row["Total Charges (Rs)"], 
        axis=1
    )
    st.session_state["SESSION_RESULTS"]["SRAS"] = signed_summary[["Entity", "Signed Charges"]]

    

