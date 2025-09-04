import pandas as pd

SESSION_RESULTS = {}

def set_dataframe_headers(df_raw, expected_col_keywords, max_rows_to_check=30):
    header_row_index = -1
    best_match_count = 0

    for i in range(min(max_rows_to_check, len(df_raw))):
        current_row_values = [str(x).strip().replace('\n', ' ').replace('  ', ' ') for x in df_raw.iloc[i].values]
        match_count = sum(1 for keyword in expected_col_keywords if any(keyword.lower() in val.lower() for val in current_row_values))
        if match_count > best_match_count:
            best_match_count = match_count
            header_row_index = i
        if best_match_count == len(expected_col_keywords):
            break

    if header_row_index == -1:
        raise ValueError("Could not automatically detect the header row.")

    df = df_raw.iloc[header_row_index:].copy()
    potential_columns = df.iloc[0].astype(str).str.strip().str.replace('\n', ' ', regex=False).str.replace('  ', ' ', regex=False)
    cols = []
    seen_cols = {}
    for col in potential_columns:
        col = col if col and col.lower() != 'nan' else 'Unnamed_Col'
        if col in seen_cols:
            seen_cols[col] += 1
            cols.append(f"{col}_{seen_cols[col]}")
        else:
            seen_cols[col] = 0
            cols.append(col)
    df.columns = cols
    return df[1:].reset_index(drop=True), header_row_index + 1

def parse_scuc_mapping_excel_from_local(file_path):
    df_raw = pd.read_excel(file_path, sheet_name=0, header=None, engine="openpyxl")
    mapping_data = []
    current_owner = None
    KNOWN_OWNER_HEADINGS_ORDERED = ['NTPC', 'NHPC', 'SJVNL', 'THDC', 'APCPL']
    KNOWN_OWNER_HEADINGS_ALL = ['NTPC', 'NHPC', 'SJVNL', 'THDC', 'APCPL', 'TOTAL APCPL']
    JUNK_VALUES = ['S. No.', 'A', 'B', 'Entity of TRAS/ SCUC Provider', 'nan']

    in_initial_block = True 
    initial_block_owner_assigned = False 

    for _, row in df_raw.iterrows():
        col_c_val = str(row.iloc[2]).strip() if len(row) > 2 and pd.notna(row.iloc[2]) else None
        col_e_val = str(row.iloc[4]).strip() if len(row) > 4 and pd.notna(row.iloc[4]) else None
        if col_c_val and col_c_val.upper() in KNOWN_OWNER_HEADINGS_ALL:
            current_owner = col_c_val.replace(' :', '').strip()
            current_owner = 'APCPL' if current_owner == 'TOTAL APCPL' else current_owner
            in_initial_block = False
        if in_initial_block and not initial_block_owner_assigned and KNOWN_OWNER_HEADINGS_ORDERED:
            current_owner = KNOWN_OWNER_HEADINGS_ORDERED[0] 
            initial_block_owner_assigned = True
        if current_owner:
            if col_c_val and col_c_val not in JUNK_VALUES and col_c_val.upper() not in KNOWN_OWNER_HEADINGS_ALL:
                mapping_data.append({'SCUC Generator': col_c_val, 'Owner Name': current_owner})
            if col_e_val and col_e_val not in JUNK_VALUES and col_e_val.upper() not in KNOWN_OWNER_HEADINGS_ALL:
                mapping_data.append({'SCUC Generator': col_e_val, 'Owner Name': current_owner})
    return pd.DataFrame(mapping_data).drop_duplicates(subset=['SCUC Generator'])
