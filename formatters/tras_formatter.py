import streamlit as st
import pandas as pd
from io import BytesIO

MAPPING_FILE = "Inputforscuc.xlsx"
ALWAYS_INCLUDE_ENTITIES = ["GAMA RF", "PPGCL (Bara)"]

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
    st.header("⚡ TRAS Charges Formatter")
    st.markdown("Processing data for **TRAS**...")

    generator_to_entity = load_generator_to_entity_mapping()

    # Check for minimum columns to access B and G (1 and 6)
    if df_raw.shape[1] < 7:
        st.error("Expected at least 7 columns in the input (Column G must contain NET CHARGES).")
        return

    # Rename by column index (B and G)
    df_raw.columns = [f"COL_{i}" for i in range(df_raw.shape[1])]
    df_raw.rename(columns={"COL_1": "TRAS Generator", "COL_6": "NET CHARGES"}, inplace=True)

    df = df_raw[["TRAS Generator", "NET CHARGES"]].copy()
    df = df.dropna(subset=["TRAS Generator", "NET CHARGES"])
    df["NET CHARGES"] = pd.to_numeric(df["NET CHARGES"], errors="coerce")

    # 🚫 Ignore NET CHARGES = 0
    df = df[df["NET CHARGES"] != 0]
    df = df.dropna(subset=["NET CHARGES"])

    # Map generators to entities
    df["Entity"] = df["TRAS Generator"].apply(
        lambda x: generator_to_entity.get(str(x).strip(), str(x).strip())
    )

    # Group by Entity and calculate totals
    summary = df.groupby("Entity", as_index=False)["NET CHARGES"].sum()
    summary.rename(columns={"NET CHARGES": "Total Charges (Rs)"}, inplace=True)

    # ✨ Ensure GAMA RF and PPGCL (Bara) are always present
    for entity in ALWAYS_INCLUDE_ENTITIES:
        if entity not in summary["Entity"].values:
            summary = pd.concat([
                summary,
                pd.DataFrame([{
                    "Entity": entity,
                    "Total Charges (Rs)": 0
                }])
            ], ignore_index=True)

    # Receivable/Payable based on sign (0 = Receivable)
    summary["Payable/Receivable"] = summary["Total Charges (Rs)"].apply(
        lambda x: "Receivable" if x >= 0 else "Payable"
    )

    # Absolute value for display
    summary["Total Charges (Rs)"] = summary["Total Charges (Rs)"].abs()

    # Display on UI
    st.subheader("📄 Generated TRAS Output")
    st.dataframe(summary)

    # Excel download excluding "Total" row
    export_df = summary[summary["Entity"].str.lower() != "total"]

    output_buffer = BytesIO()
    export_df.to_csv(output_buffer, index=False,encoding="utf-8-sig")
    output_buffer.seek(0)

    downloaded=st.download_button(
        label="📥 Download TRAS Output",
        data=output_buffer,
        file_name="tras.csv",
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
    st.session_state["SESSION_RESULTS"]["TRAS"] = signed_summary[["Entity", "Signed Charges"]]


