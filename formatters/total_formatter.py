import streamlit as st
import pandas as pd
from io import BytesIO

MAPPING_FILE = "Inputforscuc.xlsx"

# Local function to load generator → entity mapping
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
    st.header("⚡ Total Charges Formatter")
    st.markdown("Processing data for **Total Formatter**...")

    generator_to_entity = load_generator_to_entity_mapping()

    # Ensure at least 7 cols (col B index=1, col G index=6)
    if df_raw.shape[1] < 7:
        st.error("Expected at least 7 columns in the input (Generator in col B, Charges in col G).")
        return

    # Force column names
    df_raw.columns = [f"COL_{i}" for i in range(df_raw.shape[1])]
    df_raw.rename(columns={"COL_1": "Generator", "COL_6": "NET CHARGES"}, inplace=True)

    # Clean input
    df = df_raw[["Generator", "NET CHARGES"]].dropna()
    df["NET CHARGES"] = pd.to_numeric(df["NET CHARGES"], errors="coerce")
    df = df.dropna(subset=["NET CHARGES"])

    # Map generators → entities
    df["Entity"] = df["Generator"].apply(
        lambda x: generator_to_entity.get(str(x).strip(), str(x).strip())
    )

    # Group by entity
    summary = df.groupby("Entity", as_index=False)["NET CHARGES"].sum()
    summary.rename(columns={"NET CHARGES": "Total Charges (Rs)"}, inplace=True)

    # Mark Payable/Receivable
    summary["Payable/Receivable"] = summary["Total Charges (Rs)"].apply(
        lambda x: "Receivable" if x > 0 else "Payable"
    )
    summary["Total Charges (Rs)"] = summary["Total Charges (Rs)"].abs()

    # Ensure GAMA RF and PPGCL (Bara) always exist
    for entity in ["GAMA RF", "PPGCL (Bara)"]:
        if entity not in summary["Entity"].values:
            summary = pd.concat([summary, pd.DataFrame([{
                "Entity": entity, "Total Charges (Rs)": 0, "Payable/Receivable": "Receivable"
            }])], ignore_index=True)

    st.subheader("📄 Generated Total Output")
    st.dataframe(summary)

    # Save signed values in session for comparison
    if "SESSION_RESULTS" not in st.session_state:
        st.session_state["SESSION_RESULTS"] = {}

    signed_summary = summary.copy()
    signed_summary["Signed Charges"] = signed_summary.apply(
        lambda row: row["Total Charges (Rs)"] if row["Payable/Receivable"] == "Receivable"
        else -row["Total Charges (Rs)"], axis=1
    )
    st.session_state["SESSION_RESULTS"]["TOTAL"] = signed_summary[["Entity", "Signed Charges"]]

    # Download total summary
    output_buffer = BytesIO()
    summary.to_excel(output_buffer, index=False, engine="openpyxl")
    output_buffer.seek(0)
    st.download_button(
        label="📥 Download Total Output",
        data=output_buffer,
        file_name="total_output.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    # ---- Comparison Section ----
    if "SESSION_RESULTS" not in st.session_state:
        st.warning("⚠️ Please process other formatters (SRAS, SCUC, MBAS, TRAS) first.")
        return

    session_data = st.session_state["SESSION_RESULTS"]

    # Collect other formatter outputs
    available = []
    for key in ["SRAS", "SCUC", "MBAS", "TRAS"]:
        if key in session_data:
            available.append(session_data[key])

    if not available:
        st.warning("⚠️ No formatter data available for comparison.")
        return

    combined = pd.concat(available)
    comparison = combined.groupby("Entity", as_index=False)["Signed Charges"].sum()

    # Merge total vs other summaries
    final_with_diff = summary.merge(comparison, on="Entity", how="outer")
    final_with_diff.rename(columns={"Signed Charges": "Sum of Other Formatters"}, inplace=True)
    final_with_diff["Difference"] = (
        final_with_diff["Total Charges (Rs)"] - final_with_diff["Sum of Other Formatters"].abs()
    )

    st.subheader("📊 Comparison with Other Formatters")
    st.dataframe(final_with_diff)

    # Download comparison
    comp_buffer = BytesIO()
    final_with_diff.to_excel(comp_buffer, index=False, engine="openpyxl")
    comp_buffer.seek(0)
    st.download_button(
        label="📥 Download Comparison Output",
        data=comp_buffer,
        file_name="comparison_output.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
