import psycopg2
from config import Config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def setup_database():
    """Setup PostgreSQL database with required tables"""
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
        
        # Create tables
        tables = [
            """
            CREATE TABLE IF NOT EXISTS merchant_stats (
                merchant_id VARCHAR(50) PRIMARY KEY,
                total_transactions BIGINT DEFAULT 0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS customer_merchant_stats (
                customer_id VARCHAR(50),
                merchant_id VARCHAR(50),
                transaction_count INTEGER DEFAULT 0,
                avg_weight DECIMAL(10,2) DEFAULT 0.0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (customer_id, merchant_id)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS processed_chunks (
                chunk_id VARCHAR(100) PRIMARY KEY,
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status VARCHAR(20) DEFAULT 'processed'
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS detections (
                id SERIAL PRIMARY KEY,
                y_start_time TIMESTAMP,
                detection_time TIMESTAMP,
                pattern_id VARCHAR(20),
                action_type VARCHAR(50),
                customer_name VARCHAR(100),
                merchant_id VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        ]
        
        for table_sql in tables:
            cursor.execute(table_sql)
            logger.info(f"Created table: {table_sql.split()[5]}")
        
        # Create indexes for better performance
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_merchant_stats_merchant ON merchant_stats(merchant_id)",
            "CREATE INDEX IF NOT EXISTS idx_customer_merchant_stats ON customer_merchant_stats(customer_id, merchant_id)",
            "CREATE INDEX IF NOT EXISTS idx_detections_time ON detections(detection_time)"
        ]
        
        for index_sql in indexes:
            cursor.execute(index_sql)
        
        conn.commit()
        logger.info("Database setup completed successfully")
        
    except Exception as e:
        logger.error(f"Database setup failed: {e}")
        raise
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    setup_database()