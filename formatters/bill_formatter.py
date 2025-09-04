import streamlit as st
import pandas as pd
from io import BytesIO

def render(df_raw=None, _=None):
    st.header("💰 Dev Bill Formatter")
    st.markdown("Upload the **Dev Bill Excel file** to generate Payable & Receivable summary.")

    uploaded_file = st.file_uploader("Upload Dev Bill Excel", type=["xlsx"], key="dev_bill_uploader")

    if uploaded_file:
        try:
            df = pd.read_excel(uploaded_file)

            payable_df = df[['Constituents', 'Payable']].dropna()
            payable_df.columns = ['Entity', 'Amount']
            payable_df['Payable /Receivable'] = 'Payable'

            receivable_df = df[['Constituents.1', 'Receivable']].dropna()
            receivable_df.columns = ['Entity', 'Amount']
            receivable_df['Payable /Receivable'] = 'Receivable'

            final_df = pd.concat([payable_df, receivable_df], ignore_index=True)

            # Display in app
            st.subheader("📄 Generated Dev Bill Output")
            st.dataframe(final_df)

            # Export to CSV
            output_buffer = BytesIO()
            final_df.to_csv(output_buffer, index=False, encoding="utf-8-sig")
            output_buffer.seek(0)

            st.download_button(
                label="📥 Download Dev Bill Output (CSV)",
                data=output_buffer,
                file_name="dev_bill_output.csv",
                mime="text/csv"
            )

        except Exception as e:
            st.error(f"❌ Error processing Dev Bill file: {e}")
