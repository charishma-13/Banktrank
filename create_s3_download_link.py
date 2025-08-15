import boto3
import zipfile
import os
from datetime import datetime
import tempfile
from config import Config
from utils.s3_utils import S3Utils
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class S3DownloadLinkGenerator:
    def __init__(self):
        self.config = Config()
        self.s3_utils = S3Utils()
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=self.config.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=self.config.AWS_SECRET_ACCESS_KEY,
            region_name=self.config.AWS_REGION
        )
    
    def create_zip_file(self, zip_filename):
        """Create a zip file containing all output files"""
        try:
            with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # Add detection files
                self.add_s3_files_to_zip(
                    zipf, 
                    self.config.S3_RESULTS_BUCKET, 
                    'detections/', 
                    'detections'
                )
                
                # Add chunk files (sample - first 10 files)
                self.add_s3_files_to_zip(
                    zipf, 
                    self.config.S3_CHUNKS_BUCKET, 
                    'chunks/', 
                    'chunks',
                    max_files=10
                )
                
                logger.info(f"Created zip file: {zip_filename}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to create zip file: {e}")
            return False
    
    def add_s3_files_to_zip(self, zipf, bucket, prefix, folder_name, max_files=None):
        """Add files from S3 to zip"""
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=bucket,
                Prefix=prefix
            )
            
            if 'Contents' not in response:
                logger.warning(f"No files found in {bucket}/{prefix}")
                return
            
            files = response['Contents']
            if max_files:
                files = files[:max_files]
            
            for obj in files:
                key = obj['Key']
                filename = key.replace(prefix, '')
                
                if filename:  # Skip directory entries
                    # Download file to temporary location
                    with tempfile.NamedTemporaryFile() as temp_file:
                        self.s3_client.download_fileobj(bucket, key, temp_file)
                        temp_file.seek(0)
                        
                        # Add to zip
                        zipf.writestr(f"{folder_name}/{filename}", temp_file.read())
                        
            logger.info(f"Added {len(files)} files from {bucket}/{prefix}")
            
        except Exception as e:
            logger.error(f"Failed to add files from S3: {e}")
    
    def upload_zip_to_s3(self, zip_filename, s3_key):
        """Upload zip file to S3 and return download URL"""
        try:
            # Upload zip to S3
            self.s3_client.upload_file(
                zip_filename,
                self.config.S3_RESULTS_BUCKET,
                s3_key,
                ExtraArgs={'ContentType': 'application/zip'}
            )
            
            # Generate download URL (valid for 24 hours)
            download_url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.config.S3_RESULTS_BUCKET,
                    'Key': s3_key
                },
                ExpiresIn=86400  # 24 hours
            )
            
            logger.info(f"Zip file uploaded to S3: {s3_key}")
            return download_url
            
        except Exception as e:
            logger.error(f"Failed to upload zip to S3: {e}")
            return None
    
    def generate_download_link(self):
        """Generate downloadable S3 link for all output files"""
        try:
            # Create timestamp for unique filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            zip_filename = f"transaction_processing_output_{timestamp}.zip"
            s3_key = f"downloads/{zip_filename}"
            
            # Create zip file locally
            if self.create_zip_file(zip_filename):
                # Upload to S3 and get download URL
                download_url = self.upload_zip_to_s3(zip_filename, s3_key)
                
                # Clean up local file
                if os.path.exists(zip_filename):
                    os.remove(zip_filename)
                
                return download_url
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to generate download link: {e}")
            return None

def main():
    """Generate and print download link"""
    generator = S3DownloadLinkGenerator()
    download_url = generator.generate_download_link()
    
    if download_url:
        print("\n" + "="*80)
        print("SUCCESS: S3 Download Link Generated")
        print("="*80)
        print(f"Download URL: {download_url}")
        print("="*80)
        print("This URL is valid for 24 hours.")
        print("The zip file contains all detection results and sample chunk files.")
        print("="*80 + "\n")
    else:
        print("Failed to generate download link. Check logs for errors.")

if __name__ == "__main__":
    main()