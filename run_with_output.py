import subprocess
import threading
import time
import signal
import sys
import os
import logging
from config import Config

# Configure logging to show in console (Windows-friendly)
import locale
import codecs

# Set UTF-8 encoding for Windows
if os.name == 'nt':  # Windows
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer)
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer)

logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('system.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

class SystemOrchestrator:
    def __init__(self):
        self.processes = []
        self.running = True
        
    def run_mechanism_x(self):
        """Run Mechanism X with live output"""
        try:
            logger.info("Starting Mechanism X (Data Ingestion)")
            
            # Use different approach for Windows
            if os.name == 'nt':  # Windows
                process = subprocess.Popen(
                    [sys.executable, 'mechanism_x.py'], 
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.STDOUT,
                    universal_newlines=True,
                    bufsize=1
                )
            else:  # Unix/Linux/Mac
                process = subprocess.Popen(
                    [sys.executable, '-u', 'mechanism_x.py'], 
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.STDOUT,
                    universal_newlines=True,
                    bufsize=1
                )
            
            self.processes.append(('Mechanism X', process))
            
            # Read output line by line
            while self.running and process.poll() is None:
                line = process.stdout.readline()
                if line:
                    print(f"[MECHANISM-X] {line.strip()}")
                    
        except Exception as e:
            logger.error(f"Failed to start Mechanism X: {e}")
    
    def run_mechanism_y(self):
        """Run Mechanism Y with live output"""
        try:
            # Wait for Mechanism X to start
            logger.info("Waiting 10 seconds for Mechanism X to initialize...")
            time.sleep(10)
            
            logger.info("Starting Mechanism Y (Pattern Detection)")
            
            # Use different approach for Windows
            if os.name == 'nt':  # Windows
                process = subprocess.Popen(
                    [sys.executable, 'mechanism_y.py'], 
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.STDOUT,
                    universal_newlines=True,
                    bufsize=1
                )
            else:  # Unix/Linux/Mac
                process = subprocess.Popen(
                    [sys.executable, '-u', 'mechanism_y.py'], 
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.STDOUT,
                    universal_newlines=True,
                    bufsize=1
                )
            
            self.processes.append(('Mechanism Y', process))
            
            # Read output line by line
            while self.running and process.poll() is None:
                line = process.stdout.readline()
                if line:
                    print(f"[MECHANISM-Y] {line.strip()}")
                    
        except Exception as e:
            logger.error(f"Failed to start Mechanism Y: {e}")
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signal"""
        logger.info("Received shutdown signal, stopping all processes...")
        self.running = False
        
        for name, process in self.processes:
            logger.info(f"Terminating {name}")
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                logger.warning(f"Force killing {name}")
                process.kill()
        
        logger.info("All processes stopped")
        sys.exit(0)
    
    def run(self):
        """Start both mechanisms with live monitoring"""
        # Setup signal handlers (Unix only)
        if os.name != 'nt':
            signal.signal(signal.SIGINT, self.signal_handler)
            signal.signal(signal.SIGTERM, self.signal_handler)
        
        logger.info("Starting Transaction Processing System")
        
        # Start both mechanisms in separate threads
        thread_x = threading.Thread(target=self.run_mechanism_x, daemon=True)
        thread_y = threading.Thread(target=self.run_mechanism_y, daemon=True)
        
        thread_x.start()
        thread_y.start()
        
        try:
            # Keep main thread alive and show status
            counter = 0
            while self.running:
                if counter % 30 == 0:  # Every 30 seconds
                    logger.info("System running... (Press Ctrl+C to stop)")
                time.sleep(1)
                counter += 1
        except KeyboardInterrupt:
            logger.info("KeyboardInterrupt received")
            if os.name == 'nt':  # Windows
                self.signal_handler(None, None)

def check_prerequisites():
    """Check if all prerequisites are met"""
    config = Config()
    issues = []
    
    # Check AWS configuration
    if not config.AWS_ACCESS_KEY_ID:
        issues.append("❌ AWS_ACCESS_KEY_ID not set")
    if not config.AWS_SECRET_ACCESS_KEY:
        issues.append("❌ AWS_SECRET_ACCESS_KEY not set")
    if not config.S3_CHUNKS_BUCKET:
        issues.append("❌ S3_CHUNKS_BUCKET not set")
    if not config.S3_RESULTS_BUCKET:
        issues.append("❌ S3_RESULTS_BUCKET not set")
    
    # Check PostgreSQL configuration
    if not config.POSTGRES_PASSWORD:
        issues.append("❌ POSTGRES_PASSWORD not set")
    
    return issues

def main():
    """Main entry point with better UI"""
    print("\n" + "="*80)
    print("TRANSACTION PROCESSING SYSTEM - LIVE MONITOR")
    print("="*80)
    
    # Check prerequisites
    issues = check_prerequisites()
    if issues:
        print("CONFIGURATION ISSUES FOUND:")
        for issue in issues:
            print(f"   {issue}")
        print("\nPlease fix your .env file and try again")
        sys.exit(1)
    
    print("Configuration looks good!")
    print("This will start both mechanisms with live output")
    print("Mechanism X: Downloads data and uploads to S3 every second")
    print("Mechanism Y: Processes S3 chunks and detects patterns")
    print("Press Ctrl+C to stop the system")
    print("="*80 + "\n")
    
    # Give user a chance to read
    print("Starting in 3 seconds...")
    time.sleep(3)
    
    orchestrator = SystemOrchestrator()
    orchestrator.run()

if __name__ == "__main__":
    main()