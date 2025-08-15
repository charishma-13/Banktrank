import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # AWS Configuration
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
    AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
    S3_CHUNKS_BUCKET = os.getenv('S3_CHUNKS_BUCKET')
    S3_RESULTS_BUCKET = os.getenv('S3_RESULTS_BUCKET')
    
    # PostgreSQL Configuration
    POSTGRES_HOST = os.getenv('POSTGRES_HOST', 'localhost')
    POSTGRES_PORT = os.getenv('POSTGRES_PORT', '5432')
    POSTGRES_DB = os.getenv('POSTGRES_DB', 'transactions_db')
    POSTGRES_USER = os.getenv('POSTGRES_USER', 'postgres')
    POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', 'cp13')
    
    # Google Drive Configuration
    GDRIVE_FOLDER_ID = os.getenv('GDRIVE_FOLDER_ID')
    
    # Processing Configuration
    CHUNK_SIZE = 10000
    DETECTION_BATCH_SIZE = 50
    PROCESSING_INTERVAL = 1  # seconds
    
    @property
    def postgres_url(self):
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"