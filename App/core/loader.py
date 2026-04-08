import pandas as pd
import numpy as np
from core.db import get_db_connection
import logging
from core.preprocess import auto_preprocess_data

logger = logging.getLogger(__name__)

def load_data(table_name):
    try:
        conn = get_db_connection()
        if not conn: return None
        
        cursor = conn.cursor()
        query = f"SELECT * FROM {table_name}"
        cursor.execute(query)
        
        data = cursor.fetchall()
        if not data:
            conn.close()
            return pd.DataFrame() 
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        
        df = pd.DataFrame(data, columns=columns)
        df.replace(r'^\s*$', np.nan, regex=True, inplace=True)
        df = auto_preprocess_data(df)
        logger.info(f"{table_name} yüklendi. {len(df)} satır.")
        return df

    except Exception as e:
        logger.error(f"Veri yükleme hatası: {e}")
        return None

def get_tables():
    try:
        conn = get_db_connection()
        if not conn: return []

        cursor = conn.cursor()
        cursor.execute("SHOW TABLES")
        tables = [t[0] for t in cursor.fetchall()]
        conn.close()
        return tables
    except Exception as e:
        logger.error(f"Tablo listeleme hatası: {e}")
        return []