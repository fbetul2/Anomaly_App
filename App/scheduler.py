# scheduler.py
import schedule
import time
from logger_utils import AuditLogger
from core.reporting import create_instant_report


DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "SENİN_SIFREN",
    "database": "loan_db"
}

TABLE_NAME = "eticaret_satis_verisi"

def job():
    AuditLogger.log_event("AUTO REPORT", "Zamanlanmış raporlama başlatıldı")
    rapor = create_instant_report(DB_CONFIG, TABLE_NAME)
    AuditLogger.log_event("AUTO REPORT", f"Rapor olusturuldu: {rapor}")

if __name__ == "__main__":
    print("Scheduler aktif! ❇")
    schedule.every().day.at("03:00").do(job)
    while True:
        schedule.run_pending()
        time.sleep(1)
