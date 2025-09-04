import streamlit as st
import pandas as pd
from io import BytesIO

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
    st.header("⚡ MBAS Charges Formatter")
    st.markdown("Processing data for **MBAS**...")

    generator_to_entity = load_generator_to_entity_mapping()

    # Ensure input has at least 16 columns to safely access column P (index 15)
    if df_raw.shape[1] < 16:
        st.error("Expected at least 16 columns in the input (NET CHARGES at column P).")
        return

    # Override headers based on fixed positions
    df_raw.columns = [f"COL_{i}" for i in range(df_raw.shape[1])]
    df_raw.rename(columns={"COL_1": "MBAS Generator", "COL_15": "NET CHARGES"}, inplace=True)

    df = df_raw[["MBAS Generator", "NET CHARGES"]].copy()
    df = df.dropna(subset=["MBAS Generator", "NET CHARGES"])
    df["NET CHARGES"] = pd.to_numeric(df["NET CHARGES"], errors="coerce")
    df = df.dropna(subset=["NET CHARGES"])

    # Map each generator to its entity from the mapping
    df["Entity"] = df["MBAS Generator"].apply(
        lambda x: generator_to_entity.get(str(x).strip(), str(x).strip())
    )

    # Group by entity and calculate totals
    summary = df.groupby("Entity", as_index=False)["NET CHARGES"].sum()
    summary.rename(columns={"NET CHARGES": "Total Charges (Rs)"}, inplace=True)
    summary["Entity"] = summary["Entity"].replace("PPGCL", "PPGCL (Bara)")  #for making the name PPGCL --> PPGCL(Bara)


    summary["Payable/Receivable"] = summary["Total Charges (Rs)"].apply(
        lambda x: "Receivable" if x > 0 else "Payable"
    )

    summary["Total Charges (Rs)"] = summary["Total Charges (Rs)"].abs()

    st.subheader("📄 Generated MBAS Output")
    st.dataframe(summary)

    export_df = summary[summary["Entity"].str.lower() != "total"]

    output_buffer = BytesIO()
    export_df.to_csv(output_buffer, index=False, encoding="utf-8-sig")
    # export_df.to_csv(output_buffer, index=False, engine="openpyxl")
    output_buffer.seek(0)

    downlaoded = st.download_button(
        label="📥 Download MBAS Output",
        data=output_buffer,
        file_name="mbas.csv",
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
    st.session_state["SESSION_RESULTS"]["MBAS"] = signed_summary[["Entity", "Signed Charges"]]


