import logging
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = "system_audit.log"
FULL_LOG_PATH = os.path.join(LOG_DIR, LOG_FILE)

if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)
logger = logging.getLogger("AnomalyApp_Audit")
logger.setLevel(logging.INFO)

if logger.hasHandlers():
    logger.handlers.clear()

file_handler = logging.FileHandler(FULL_LOG_PATH, encoding='utf-8')
formatter = logging.Formatter('%(asctime)s - [%(levelname)s] - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

class AuditLogger:
    @staticmethod
    def log_event(action, details, status="SUCCESS"):
        try:
            message = f"ACTION: {action} | DETAILS: {details} | STATUS: {status}"
            logger.info(message)
            for h in logger.handlers:
                h.flush()
        except Exception as e:
            print(f"Log Hatası: {e}")

    @staticmethod
    def log_error(process_name, error_message):
        try:
            message = f"PROCESS: {process_name} | ERROR: {error_message}"
            logger.error(message)
            for h in logger.handlers:
                h.flush()
        except Exception as e:
            print(f"Log Hatası: {e}")