import mysql.connector
import pandas as pd
from fpdf import FPDF
import os
from datetime import datetime

# --- KESİN YOL AYARI ---
# Bu dosya core/ içindedir. Bir üst klasöre (ana dizine) çıkıyoruz.
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR) # Ana Dizin

LOG_FILE_PATH = os.path.join(ROOT_DIR, "logs", "system_audit.log")
REPORT_DIR = os.path.join(ROOT_DIR, "reports")

if not os.path.exists(REPORT_DIR):
    os.makedirs(REPORT_DIR)

class PDFReport(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 14)
        self.cell(0, 10, 'VERI KALITE VE DENETIM RAPORU', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Sayfa {self.page_no()}', 0, 0, 'C')

def clean_text(text):
    """PDF için Türkçe karakter temizliği"""
    if text is None: return ""
    text = str(text)
    replacements = {'ğ': 'g', 'Ğ': 'G', 'ş': 's', 'Ş': 'S', 'ı': 'i', 'İ': 'I', 'ü': 'u', 'Ü': 'U', 'ö': 'o', 'Ö': 'O', 'ç': 'c', 'Ç': 'C'}
    for search, replace in replacements.items():
        text = text.replace(search, replace)
    return text

def get_log_history(limit=50):
    if not os.path.exists(LOG_FILE_PATH):
        return [], {"repair": 0, "delete": 0, "error": 0}

    logs = []
    stats = {"repair": 0, "delete": 0, "error": 0}

    try:
        with open(LOG_FILE_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()
            recent_lines = lines[-limit:]
            
            for line in recent_lines:
                clean_line = line.strip()
                if not clean_line: continue
                
                low = clean_line.lower()
                if any(x in low for x in ["repair", "fix", "onarim", "medyan"]):
                    stats["repair"] += 1
                if any(x in low for x in ["delete", "sil", "remove"]):
                    stats["delete"] += 1
                if any(x in low for x in ["error", "hata", "fail"]):
                    stats["error"] += 1
                
                logs.append(clean_line)
                
        return logs, stats
    except Exception as e:
        return [f"Log okuma hatasi: {e}"], stats

def create_instant_report(db_config, table_name):
    try:
        conn = mysql.connector.connect(**db_config)
        query = f"SELECT * FROM {table_name}"
        df = pd.read_sql(query, conn)
        conn.close()

        if df.empty:
            return "HATA: Tablo boş."

        logs, stats = get_log_history(limit=40)

        pdf = PDFReport()
        pdf.add_page()
        
        timestamp = datetime.now().strftime("%d.%m.%Y %H:%M")
        pdf.set_font("Arial", size=10)
        pdf.cell(0, 6, clean_text(f"Rapor Tarihi: {timestamp}"), 0, 1)

        pdf.ln(5)
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 6, clean_text("1. VERI OZETI"), 0, 1)
        pdf.set_font("Arial", size=10)
        pdf.cell(0, 6, clean_text(f"- Toplam Kayit: {len(df)}"), 0, 1)
        pdf.cell(0, 6, clean_text(f"- Eksik Veri (NULL): {df.isnull().sum().sum()}"), 0, 1)

        pdf.ln(5)
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 6, clean_text("2. SISTEM AKSIYONLARI"), 0, 1)
        pdf.set_font("Arial", size=10)
        pdf.cell(0, 6, clean_text(f"- Otomatik Onarim: {stats['repair']}"), 0, 1)
        pdf.cell(0, 6, clean_text(f"- Silinen Veri: {stats['delete']}"), 0, 1)
        pdf.cell(0, 6, clean_text(f"- Sistem Hatasi: {stats['error']}"), 0, 1)
        pdf.ln(5)
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 6, clean_text("3. ISLEM GECMISI (LOGLAR)"), 0, 1)
        
        pdf.set_font("Courier", size=8)
        if not logs:
            pdf.cell(0, 5, clean_text("- Kayit Yok -"), 0, 1)
        else:
  
            for line in reversed(logs):
                pdf.multi_cell(0, 4, clean_text(line), border=0)
                pdf.ln(1)

        filename = f"Rapor_{table_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join(REPORT_DIR, filename)
        pdf.output(filepath)
   
        return filepath

    except Exception as e:
        return f"Rapor Hatası: {str(e)}"