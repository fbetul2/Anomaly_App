import pandas as pd
import numpy as np

def auto_preprocess_data(df):
 
    cat_cols = df.select_dtypes(include=['object']).columns
    for col in cat_cols:
        try:
            df[col] = df[col].str.strip()
        except:
            pass

    for col in df.columns:
        col_lower = col.lower()
        if 'tarih' in col_lower or 'date' in col_lower or 'time' in col_lower:
            try:
                df[col] = pd.to_datetime(df[col], errors='coerce')
            except:
                pass

    for col in df.columns:
        if 'id' in col.lower() and pd.api.types.is_float_dtype(df[col]):
            try:
                df[col] = df[col].astype('Int64') 
            except:
                pass

    return df