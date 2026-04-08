import mysql.connector
import streamlit as st
from core.logger import logger

def get_db_connection(manual_config=None):

    config = None
    if manual_config:
        config = manual_config
    elif 'db_config' in st.session_state and st.session_state.db_config:
        config = st.session_state.db_config
    if not config:
        return None
    try:
        conn = mysql.connector.connect(**config)
        return conn
    except Exception as e:
        logger.error(f"DB Bağlantı Hatası: {e}")
        raise e 