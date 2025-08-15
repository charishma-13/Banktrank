import time
import pandas as pd
import numpy as np
from datetime import datetime
import pytz
from collections import defaultdict
from config import Config
from utils.s3_utils import S3Utils
from utils.db_utils import DatabaseUtils
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MechanismY:
    def __init__(self):
        self.config = Config()
        self.s3_utils = S3Utils()
        self.db_utils = DatabaseUtils()
        self.ist = pytz.timezone('Asia/Kolkata')
        self.start_time = datetime.now(self.ist)
        self.pending_detections = []
        
    def process_chunk(self, chunk_df, chunk_id):
        """Process a single chunk and update statistics"""
        try:
            # Update merchant transaction counts
            merchant_counts = chunk_df.groupby('merchant').size().to_dict()
            for merchant_id, count in merchant_counts.items():
                self.db_utils.update_merchant_stats(merchant_id, count)
            
            # Update customer-merchant statistics
            stats_data = []
            for (customer_id, merchant_id), group in chunk_df.groupby(['customer', 'merchant']):
                count = int(len(group))  # Convert to Python int
                avg_weight = float(group['Weight'].mean()) if 'Weight' in group.columns else 1.0
                # Ensure all values are Python native types, not numpy
                customer_id = str(customer_id)
                merchant_id = str(merchant_id)
                stats_data.append((customer_id, merchant_id, count, avg_weight))
            
            if stats_data:
                self.db_utils.update_customer_merchant_stats(stats_data)
            
            # Mark chunk as processed
            self.db_utils.mark_chunk_processed(chunk_id)
            
            logger.info(f"Processed chunk {chunk_id} with {len(chunk_df)} transactions")
            
        except Exception as e:
            logger.error(f"Failed to process chunk {chunk_id}: {e}")
    
    def detect_pattern_1(self):
        """
        PatId1 - A customer in the top 10 percentile for transaction count 
        with bottom 10% percentile weight wants UPGRADE
        Only after merchant has 50K+ total transactions
        """
        detections = []
        
        try:
            # Get all merchants with 50K+ transactions
            with self.db_utils.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT merchant_id, total_transactions 
                    FROM merchant_stats 
                    WHERE total_transactions >= 50000
                """)
                eligible_merchants = cursor.fetchall()
            
            for merchant in eligible_merchants:
                merchant_id = merchant['merchant_id']
                
                # Get customer stats for this merchant
                customers = self.db_utils.get_customers_for_pattern_detection(merchant_id)
                
                if len(customers) < 10:  # Need sufficient data for percentiles
                    continue
                
                # Convert to DataFrame for easier processing
                df = pd.DataFrame(customers)
                
                # Convert decimal columns to float to avoid type conflicts
                df['transaction_count'] = df['transaction_count'].astype(float)
                df['avg_weight'] = df['avg_weight'].astype(float)
                
                # Calculate percentiles
                transaction_90th = np.percentile(df['transaction_count'], 90)
                weight_10th = np.percentile(df['avg_weight'], 10)
                
                # Find customers in top 10% transaction count AND bottom 10% weight
                eligible_customers = df[
                    (df['transaction_count'] >= transaction_90th) & 
                    (df['avg_weight'] <= weight_10th)
                ]
                
                # Create detections for eligible customers
                for _, customer in eligible_customers.iterrows():
                    detection = {
                        'YStartTime': self.start_time.strftime("%Y-%m-%d %H:%M:%S"),
                        'detectionTime': datetime.now(self.ist).strftime("%Y-%m-%d %H:%M:%S"),
                        'patternId': 'PatId1',
                        'ActionType': 'UPGRADE',
                        'customerName': customer['customer_id'],
                        'MerchantId': merchant_id
                    }
                    detections.append(detection)
                    
                    # Also save to database
                    self.db_utils.save_detection(
                        self.start_time,
                        datetime.now(self.ist),
                        'PatId1',
                        'UPGRADE',
                        customer['customer_id'],
                        merchant_id
                    )
                
                logger.info(f"Found {len(eligible_customers)} pattern matches for merchant {merchant_id}")
        
        except Exception as e:
            logger.error(f"Failed to detect pattern 1: {e}")
        
        return detections
    
    def save_detections_to_s3(self, detections):
        """Save detections to S3 in batches of 50"""
        if not detections:
            return
        
        # Process in batches of 50
        batch_size = self.config.DETECTION_BATCH_SIZE
        for i in range(0, len(detections), batch_size):
            batch = detections[i:i + batch_size]
            
            # Create unique filename
            timestamp = datetime.now(self.ist).strftime("%Y%m%d_%H%M%S")
            batch_num = i // batch_size + 1
            filename = f"detection_{timestamp}_{batch_num:03d}.json"
            
            # Upload to S3
            if self.s3_utils.upload_detections_to_s3(batch, filename):
                logger.info(f"Uploaded {len(batch)} detections to {filename}")
            else:
                logger.error(f"Failed to upload detections batch {batch_num}")
    
    def run(self):
        """Main execution loop for Mechanism Y"""
        logger.info("Starting Mechanism Y - Pattern Detection")
        
        try:
            while True:
                start_time = time.time()
                
                # Get list of processed chunks from database
                processed_chunks = set(self.db_utils.get_processed_chunks())
                
                # Get unprocessed chunks from S3
                unprocessed_chunks = self.s3_utils.list_unprocessed_chunks(processed_chunks)
                
                # Process new chunks
                for chunk_filename in unprocessed_chunks:
                    logger.info(f"Processing new chunk: {chunk_filename}")
                    
                    # Download chunk from S3
                    chunk_df = self.s3_utils.download_chunk_from_s3(chunk_filename)
                    
                    if chunk_df is not None:
                        # Process the chunk
                        self.process_chunk(chunk_df, chunk_filename)
                        
                        # Run pattern detection
                        detections = self.detect_pattern_1()
                        
                        # Add to pending detections
                        self.pending_detections.extend(detections)
                        
                        # Save detections if we have enough
                        if len(self.pending_detections) >= self.config.DETECTION_BATCH_SIZE:
                            self.save_detections_to_s3(self.pending_detections[:self.config.DETECTION_BATCH_SIZE])
                            self.pending_detections = self.pending_detections[self.config.DETECTION_BATCH_SIZE:]
                
                # Save any remaining detections periodically
                if self.pending_detections and len(self.pending_detections) > 0:
                    # Save pending detections if we've been waiting too long
                    current_time = time.time()
                    if current_time - start_time > 30:  # 30 seconds timeout
                        self.save_detections_to_s3(self.pending_detections)
                        self.pending_detections = []
                
                # Wait before next iteration
                elapsed = time.time() - start_time
                sleep_time = max(0, self.config.PROCESSING_INTERVAL - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
        except KeyboardInterrupt:
            logger.info("Mechanism Y stopped by user")
            
            # Save any remaining detections before shutting down
            if self.pending_detections:
                self.save_detections_to_s3(self.pending_detections)
                
        except Exception as e:
            logger.error(f"Mechanism Y failed: {e}")

if __name__ == "__main__":
    mechanism_y = MechanismY()
    mechanism_y.run()