import subprocess
import threading
import time
import signal
import sys
import logging
from config import Config

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SystemOrchestrator:
    def __init__(self):
        self.processes = []
        self.running = True
        
    def run_mechanism_x(self):
        """Run Mechanism X in subprocess"""
        try:
            logger.info("Starting Mechanism X (Data Ingestion)")
            process = subprocess.Popen([sys.executable, 'mechanism_x.py'], 
                                     stdout=subprocess.PIPE, 
                                     stderr=subprocess.STDOUT,
                                     universal_newlines=True)
            self.processes.append(('Mechanism X', process))
            
            # Log output
            for line in iter(process.stdout.readline, ''):
                if line:
                    logger.info(f"[Mechanism X] {line.strip()}")
                if not self.running:
                    break
                    
        except Exception as e:
            logger.error(f"Failed to start Mechanism X: {e}")
    
    def run_mechanism_y(self):
        """Run Mechanism Y in subprocess"""
        try:
            # Wait a bit for Mechanism X to start
            time.sleep(5)
            
            logger.info("Starting Mechanism Y (Pattern Detection)")
            process = subprocess.Popen([sys.executable, 'mechanism_y.py'], 
                                     stdout=subprocess.PIPE, 
                                     stderr=subprocess.STDOUT,
                                     universal_newlines=True)
            self.processes.append(('Mechanism Y', process))
            
            # Log output
            for line in iter(process.stdout.readline, ''):
                if line:
                    logger.info(f"[Mechanism Y] {line.strip()}")
                if not self.running:
                    break
                    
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
        
        sys.exit(0)
    
    def run(self):
        """Start both mechanisms"""
        # Setup signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        logger.info("Starting Transaction Processing System")
        
        # Start both mechanisms in separate threads
        thread_x = threading.Thread(target=self.run_mechanism_x)
        thread_y = threading.Thread(target=self.run_mechanism_y)
        
        thread_x.daemon = True
        thread_y.daemon = True
        
        thread_x.start()
        thread_y.start()
        
        try:
            # Keep main thread alive
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.signal_handler(signal.SIGINT, None)

def main():
    """Main entry point"""
    print("\n" + "="*80)
    print("TRANSACTION PROCESSING SYSTEM")
    print("="*80)
    print("This will start both Mechanism X (Data Ingestion) and Mechanism Y (Pattern Detection)")
    print("Press Ctrl+C to stop the system")
    print("="*80 + "\n")
    
    # Verify configuration
    config = Config()
    if not all([config.AWS_ACCESS_KEY_ID, config.AWS_SECRET_ACCESS_KEY, 
                config.S3_CHUNKS_BUCKET, config.S3_RESULTS_BUCKET]):
        print("ERROR: AWS configuration incomplete. Please check your .env file.")
        sys.exit(1)
    
    orchestrator = SystemOrchestrator()
    orchestrator.run()

if __name__ == "__main__":
    main()