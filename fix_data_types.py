import psycopg2
from config import Config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def clean_database():
    """Clean and reset database to fix any data type issues"""
    config = Config()
    
    try:
        conn = psycopg2.connect(
            host=config.POSTGRES_HOST,
            port=config.POSTGRES_PORT,
            database=config.POSTGRES_DB,
            user=config.POSTGRES_USER,
            password=config.POSTGRES_PASSWORD
        )
        cursor = conn.cursor()
        
        # Clear all data to start fresh
        cursor.execute("TRUNCATE TABLE detections CASCADE")
        cursor.execute("TRUNCATE TABLE processed_chunks CASCADE")
        cursor.execute("TRUNCATE TABLE customer_merchant_stats CASCADE")
        cursor.execute("TRUNCATE TABLE merchant_stats CASCADE")
        
        conn.commit()
        logger.info("Database cleaned successfully - ready for restart")
        
    except Exception as e:
        logger.error(f"Failed to clean database: {e}")
        raise
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    print("Cleaning database to fix data type issues...")
    clean_database()
    print("Database cleaned. You can now restart the system:")
    print("python run_complete_system.py")