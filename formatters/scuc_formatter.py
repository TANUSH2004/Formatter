import streamlit as st
import pandas as pd
from io import BytesIO
from utils.common import set_dataframe_headers

MAPPING_FILE = "Inputforscuc.xlsx"

def load_generator_to_entity_mapping():
    try:
        df = pd.read_excel(MAPPING_FILE, header=0)
        mapping = {}
        for entity in df.columns:
            for gen in df[entity].dropna():
                mapping[str(gen).strip()] = str(entity).strip()
        return mapping
    except Exception as e:
        st.error(f"Failed to load mapping: {e}")
        return {}

def render(df_raw, _):
    st.header("⚡ SCUC Charges Formatter")
    st.markdown("Processing data for **SCUC**...")

    generator_to_entity = load_generator_to_entity_mapping()

    # Ensure input has at least 7 columns to safely access column G (index 6)
    if df_raw.shape[1] < 7:
        st.error("Expected at least 7 columns in the input (NET CHARGES at column G).")
        return

    # Override headers based on fixed position: Generator = col 1, Net Charges = col 6 (G)
    df_raw.columns = [f"COL_{i}" for i in range(df_raw.shape[1])]
    df_raw.rename(columns={"COL_1": "SCUC Generator", "COL_6": "NET CHARGES"}, inplace=True)

    df = df_raw[["SCUC Generator", "NET CHARGES"]].copy()
    df = df.dropna(subset=["SCUC Generator", "NET CHARGES"])
    df["NET CHARGES"] = pd.to_numeric(df["NET CHARGES"], errors="coerce")
    df = df.dropna(subset=["NET CHARGES"])

    # Map each generator to its entity from the mapping
    df["Entity"] = df["SCUC Generator"].apply(
        lambda x: generator_to_entity.get(str(x).strip(), str(x).strip())
    )

    # Group by entity and calculate totals
    summary = df.groupby("Entity", as_index=False)["NET CHARGES"].sum()
    summary.rename(columns={"NET CHARGES": "Total Charges (Rs)"}, inplace=True)

    # Determine Payable/Receivable from sign BEFORE converting to abs
    summary["Payable/Receivable"] = summary["Total Charges (Rs)"].apply(
        lambda x: "Receivable" if x > 0 else "Payable"
    )

    # Convert all charges to absolute values for display
    summary["Total Charges (Rs)"] = summary["Total Charges (Rs)"].abs()

    # Display the result
    st.subheader("📄 Generated SCUC Output")
    st.dataframe(summary)

    # Prepare output without any 'Total' row (if user adds it manually)
    export_df = summary[summary["Entity"].str.lower() != "total"]

    output_buffer = BytesIO()
    export_df.to_csv(output_buffer, index=False, encoding="utf-8-sig")
    output_buffer.seek(0)

    downloaded= st.download_button(
        label="📥 Download SCUC Output",
        data=output_buffer,
        file_name="scuc.csv",
        mime="text/csv"
    )
        # ✅ Save signed summary to session for Total Formatter comparison
    if "SESSION_RESULTS" not in st.session_state:
        st.session_state["SESSION_RESULTS"] = {}

    signed_summary = summary.copy()
    signed_summary["Signed Charges"] = signed_summary.apply(
        lambda row: row["Total Charges (Rs)"] if row["Payable/Receivable"] == "Receivable" else -row["Total Charges (Rs)"], 
        axis=1
    )
    st.session_state["SESSION_RESULTS"]["SCUC"] = signed_summary[["Entity", "Signed Charges"]]
