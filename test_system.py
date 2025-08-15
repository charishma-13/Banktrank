import os
import sys
from config import Config
from utils.s3_utils import S3Utils
from utils.db_utils import DatabaseUtils
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_configuration():
    """Test system configuration"""
    print("\n🔧 Testing Configuration...")
    
    config = Config()
    issues = []
    
    # Test environment variables
    if not config.AWS_ACCESS_KEY_ID:
        issues.append("❌ AWS_ACCESS_KEY_ID missing")
    else:
        print(f"✅ AWS_ACCESS_KEY_ID: {config.AWS_ACCESS_KEY_ID[:10]}...")
    
    if not config.AWS_SECRET_ACCESS_KEY:
        issues.append("❌ AWS_SECRET_ACCESS_KEY missing")  
    else:
        print(f"✅ AWS_SECRET_ACCESS_KEY: {'*' * 20}")
    
    if not config.S3_CHUNKS_BUCKET:
        issues.append("❌ S3_CHUNKS_BUCKET missing")
    else:
        print(f"✅ S3_CHUNKS_BUCKET: {config.S3_CHUNKS_BUCKET}")
    
    if not config.S3_RESULTS_BUCKET:
        issues.append("❌ S3_RESULTS_BUCKET missing")
    else:
        print(f"✅ S3_RESULTS_BUCKET: {config.S3_RESULTS_BUCKET}")
    
    return len(issues) == 0, issues

def test_s3_connection():
    """Test S3 connectivity"""
    print("\n☁️ Testing S3 Connection...")
    
    try:
        s3_utils = S3Utils()
        
        # Try to list buckets (this tests connection)
        import boto3
        s3_client = boto3.client(
            's3',
            aws_access_key_id=Config().AWS_ACCESS_KEY_ID,
            aws_secret_access_key=Config().AWS_SECRET_ACCESS_KEY,
            region_name=Config().AWS_REGION
        )
        
        response = s3_client.list_buckets()
        print(f"✅ S3 Connection successful - Found {len(response['Buckets'])} buckets")
        
        # Check if our buckets exist
        bucket_names = [bucket['Name'] for bucket in response['Buckets']]
        
        if Config().S3_CHUNKS_BUCKET in bucket_names:
            print(f"✅ Chunks bucket exists: {Config().S3_CHUNKS_BUCKET}")
        else:
            print(f"❌ Chunks bucket missing: {Config().S3_CHUNKS_BUCKET}")
            return False
            
        if Config().S3_RESULTS_BUCKET in bucket_names:
            print(f"✅ Results bucket exists: {Config().S3_RESULTS_BUCKET}")
        else:
            print(f"❌ Results bucket missing: {Config().S3_RESULTS_BUCKET}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ S3 Connection failed: {e}")
        return False

def test_database_connection():
    """Test database connectivity"""
    print("\n🗄️ Testing Database Connection...")
    
    try:
        db_utils = DatabaseUtils()
        conn = db_utils.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        print("✅ Database connection successful")
        return True
        
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

def test_file_structure():
    """Test if all required files exist"""
    print("\n📁 Testing File Structure...")
    
    required_files = [
        'config.py',
        'mechanism_x.py', 
        'mechanism_y.py',
        'utils/s3_utils.py',
        'utils/db_utils.py',
        '.env'
    ]
    
    all_exist = True
    for file in required_files:
        if os.path.exists(file):
            print(f"✅ {file}")
        else:
            print(f"❌ {file} - MISSING")
            all_exist = False
    
    return all_exist

def main():
    """Run all tests"""
    print("🧪 SYSTEM DIAGNOSTIC TEST")
    print("="*50)
    
    tests_passed = 0
    total_tests = 4
    
    # Test 1: Configuration
    config_ok, issues = test_configuration()
    if config_ok:
        tests_passed += 1
        print("✅ Configuration test PASSED")
    else:
        print("❌ Configuration test FAILED")
        for issue in issues:
            print(f"   {issue}")
    
    # Test 2: File structure
    if test_file_structure():
        tests_passed += 1
        print("✅ File structure test PASSED")
    else:
        print("❌ File structure test FAILED")
    
    # Test 3: Database
    if test_database_connection():
        tests_passed += 1
        print("✅ Database test PASSED")
    else:
        print("❌ Database test FAILED")
    
    # Test 4: S3
    if test_s3_connection():
        tests_passed += 1
        print("✅ S3 connection test PASSED")
    else:
        print("❌ S3 connection test FAILED")
    
    # Summary
    print("\n" + "="*50)
    print(f"🏁 DIAGNOSTIC COMPLETE: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("🎉 All systems ready! You can run:")
        print("   python run_with_output.py")
    else:
        print("⚠️ Please fix the issues above before running the system")
    
    print("="*50)

if __name__ == "__main__":
    main()