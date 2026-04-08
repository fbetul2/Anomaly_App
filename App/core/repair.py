import pandas as pd
from core.db import get_db_connection
from core.logger import logger

def delete_records(table_name, pk_col, ids):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        s_ids = ",".join([f"'{x}'" for x in ids]) 
        
        sql = f"DELETE FROM {table_name} WHERE {pk_col} IN ({s_ids})"
        cursor.execute(sql)
        count = cursor.rowcount
        
        conn.commit()
        conn.close()
        logger.info(f"Kayıt silindi: {count} adet. Tablo: {table_name}")
        return count, None
    except Exception as e:
        logger.error(f"Silme Hatası: {e}")
        return 0, str(e)

def update_single_column(table_name, pk_col, target_col, ids, new_value, progress_bar=None):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        count = 0
        total = len(ids)
        
        for i, uid in enumerate(ids):
            sql = f"UPDATE {table_name} SET {target_col} = %s WHERE {pk_col} = %s"
            cursor.execute(sql, (new_value, uid))
            count += 1
            if progress_bar:
                progress_bar.progress((i + 1) / total)
                
        conn.commit()
        conn.close()
        logger.info(f"Kayıt güncellendi: {count} adet. Tablo: {table_name}, Sütun: {target_col}")
        return count, None
    except Exception as e:
        logger.error(f"Güncelleme Hatası: {e}")
        return 0, str(e)