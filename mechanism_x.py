import time
import pandas as pd
from datetime import datetime
import pytz
import os
from config import Config
from utils.s3_utils import S3Utils
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MechanismX:
    def __init__(self):
        self.config = Config()
        self.s3_utils = S3Utils()
        self.current_offset = 0
        self.transactions_df = None
        self.customer_importance_df = None
        self.ist = pytz.timezone('Asia/Kolkata')
        
    def load_data_locally(self):
        """Load CSV files from local directory"""
        logger.info("Loading data from local CSV files...")

        try:
            # Load local CSVs
            transactions_path = r"C:\Users\Praju\Desktop\project\project\transactions.csv"
            customer_importance_path = r"C:\Users\Praju\Desktop\project\project\CustomerImportance.csv"

            self.transactions_df = pd.read_csv(transactions_path)
            self.customer_importance_df = pd.read_csv(customer_importance_path)

            # Clean up column names
            self.transactions_df.columns = self.transactions_df.columns.str.strip().str.replace("'", "")
            self.customer_importance_df.columns = self.customer_importance_df.columns.str.strip().str.replace("'", "")

            # Clean up string values
            for col in self.transactions_df.columns:
                if self.transactions_df[col].dtype == 'object':
                    self.transactions_df[col] = self.transactions_df[col].astype(str).str.replace("'", "").str.strip()

            for col in self.customer_importance_df.columns:
                if self.customer_importance_df[col].dtype == 'object':
                    self.customer_importance_df[col] = self.customer_importance_df[col].astype(str).str.replace("'", "").str.strip()

            logger.info(f"Loaded {len(self.transactions_df)} transactions")
            logger.info(f"Loaded {len(self.customer_importance_df)} customer importance records")

            # Merge customer importance data with transactions for weight information
            self.transactions_df = self.transactions_df.merge(
                self.customer_importance_df[['Source', 'Target', 'Weight', 'typeTrans']],
                left_on=['customer', 'merchant', 'category'],
                right_on=['Source', 'Target', 'typeTrans'],
                how='left'
            ).drop(['Source', 'Target', 'typeTrans'], axis=1)

            # Fill missing weights with 1.0
            self.transactions_df['Weight'] = self.transactions_df['Weight'].fillna(1.0)

            return True

        except Exception as e:
            logger.error(f"Failed to load local CSV files: {e}")
            return False
    
    def get_next_chunk(self):
        """Get next chunk of transactions"""
        if self.transactions_df is None:
            logger.error("Transactions data not loaded")
            return None
            
        end_offset = min(self.current_offset + self.config.CHUNK_SIZE, len(self.transactions_df))
        
        if self.current_offset >= len(self.transactions_df):
            logger.info("All transactions processed, resetting to beginning")
            self.current_offset = 0
            end_offset = min(self.config.CHUNK_SIZE, len(self.transactions_df))
        
        chunk = self.transactions_df.iloc[self.current_offset:end_offset].copy()
        self.current_offset = end_offset
        
        logger.info(f"Created chunk with {len(chunk)} transactions (offset: {self.current_offset-len(chunk)} to {self.current_offset})")
        return chunk
    
    def run(self):
        """Main execution loop for Mechanism X"""
        logger.info("Starting Mechanism X - Data Ingestion")
        
        # Load data locally instead of downloading
        if not self.load_data_locally():
            logger.error("Failed to load initial data")
            return
        
        chunk_counter = 0
        
        try:
            while True:
                start_time = time.time()
                
                # Get next chunk
                chunk = self.get_next_chunk()
                if chunk is None or chunk.empty:
                    logger.warning("No data available for chunking")
                    time.sleep(self.config.PROCESSING_INTERVAL)
                    continue
                
                # Create unique filename with timestamp
                timestamp = datetime.now(self.ist).strftime("%Y%m%d_%H%M%S")
                chunk_filename = f"chunk_{timestamp}_{chunk_counter:06d}.csv"
                
                # Upload to S3
                if self.s3_utils.upload_chunk_to_s3(chunk, chunk_filename):
                    logger.info(f"Successfully uploaded {chunk_filename}")
                    chunk_counter += 1
                else:
                    logger.error(f"Failed to upload {chunk_filename}")
                
                # Wait for next interval
                elapsed = time.time() - start_time
                sleep_time = max(0, self.config.PROCESSING_INTERVAL - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
        except KeyboardInterrupt:
            logger.info("Mechanism X stopped by user")
        except Exception as e:
            logger.error(f"Mechanism X failed: {e}")

if __name__ == "__main__":
    # Ensure required directories exist
    os.makedirs("utils", exist_ok=True)
    
    # Create __init__.py for utils package
    with open("utils/__init__.py", "w") as f:
        f.write("")
    
    mechanism_x = MechanismX()
    mechanism_x.run()
