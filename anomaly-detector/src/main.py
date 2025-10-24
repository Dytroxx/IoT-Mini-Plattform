"""Anomaly Detector Service - Main Entry Point."""
import logging
import os
import sys
import signal
from config import Config
from detector import AnomalyDetector
from db_client import AnomalyDBClient
from mqtt_handler import AnomalyMQTTHandler


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class AnomalyDetectorService:
    """Main service orchestrator."""
    
    def __init__(self):
        self.config = Config()
        self.db_client = None
        self.detector = None
        self.mqtt_handler = None
        self.running = False
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.shutdown()
        sys.exit(0)
    
    def initialize(self):
        """Initialize all service components."""
        logger.info("=" * 60)
        logger.info("Starting Anomaly Detector Service")
        logger.info("=" * 60)
        logger.info(f"Configuration: {self.config}")
        
        # Initialize database client
        logger.info("Initializing database client...")
        self.db_client = AnomalyDBClient(self.config.database_url)
        
        # Initialize detector
        logger.info("Initializing anomaly detector...")
        self.detector = AnomalyDetector(contamination=self.config.contamination)
        
        # Load or train model
        if os.path.exists(self.config.model_path):
            logger.info(f"Loading pre-trained model from {self.config.model_path}")
            try:
                self.detector.load_model(self.config.model_path)
                logger.info("✓ Model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load model: {e}")
                logger.info("Falling back to training new model...")
                self._train_initial_model()
        else:
            logger.info("No pre-trained model found, training new model...")
            self._train_initial_model()
        
        # Initialize MQTT handler
        logger.info("Initializing MQTT handler...")
        self.mqtt_handler = AnomalyMQTTHandler(
            broker=self.config.mqtt_broker,
            port=self.config.mqtt_port,
            detector=self.detector,
            db_client=self.db_client,
            retrain_callback=self._retrain_model,
            retrain_interval=self.config.retrain_interval
        )
        
        logger.info("✓ Service initialization complete")
    
    def _train_initial_model(self):
        """Train initial model from database."""
        try:
            # Fetch training data
            training_data = self.db_client.fetch_training_data(
                limit=self.config.detection_window
            )
            
            if training_data.empty:
                logger.warning(
                    "No training data available in database. "
                    "Model will be trained when sufficient data arrives."
                )
                return
            
            # Train model
            self.detector.train(training_data)
            
            # Save model
            self.detector.save_model(self.config.model_path)
            
            logger.info(
                f"✓ Initial model trained on {len(training_data)} samples "
                f"and saved to {self.config.model_path}"
            )
            
        except Exception as e:
            logger.error(f"Initial training failed: {e}", exc_info=True)
            raise
    
    def _retrain_model(self):
        """Retrain model with latest data."""
        logger.info("Starting model retraining...")
        
        try:
            # Fetch latest training data
            training_data = self.db_client.fetch_training_data(
                limit=self.config.detection_window
            )
            
            if len(training_data) < 10:
                logger.warning(
                    f"Insufficient data for retraining ({len(training_data)} samples)"
                )
                return
            
            # Retrain
            self.detector.train(training_data)
            
            # Save updated model
            self.detector.save_model(self.config.model_path)
            
            # Log stats
            stats = self.mqtt_handler.get_stats()
            logger.info(
                f"✓ Model retrained successfully "
                f"(Total messages: {stats['messages_processed']}, "
                f"Anomalies: {stats['anomalies_detected']}, "
                f"Rate: {stats['anomaly_rate']:.2%})"
            )
            
        except Exception as e:
            logger.error(f"Retraining failed: {e}", exc_info=True)
    
    def run(self):
        """Run the service."""
        self.running = True
        
        try:
            # Connect to MQTT broker
            self.mqtt_handler.connect()
            
            logger.info("=" * 60)
            logger.info("Service is running - listening for telemetry messages")
            logger.info("Press Ctrl+C to stop")
            logger.info("=" * 60)
            
            # Start MQTT loop (blocking)
            self.mqtt_handler.loop_forever()
            
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
            self.shutdown()
        except Exception as e:
            logger.error(f"Service error: {e}", exc_info=True)
            self.shutdown()
            raise
    
    def shutdown(self):
        """Gracefully shutdown service."""
        if not self.running:
            return
        
        logger.info("Shutting down service...")
        
        if self.mqtt_handler:
            try:
                # Get final stats
                stats = self.mqtt_handler.get_stats()
                logger.info(
                    f"Final statistics - "
                    f"Messages: {stats['messages_processed']}, "
                    f"Anomalies: {stats['anomalies_detected']}, "
                    f"Rate: {stats['anomaly_rate']:.2%}"
                )
                
                # Disconnect MQTT
                self.mqtt_handler.disconnect()
            except Exception as e:
                logger.error(f"Error during MQTT shutdown: {e}")
        
        # Save final model state
        if self.detector and self.detector.is_trained:
            try:
                self.detector.save_model(self.config.model_path)
                logger.info("Final model state saved")
            except Exception as e:
                logger.error(f"Failed to save final model: {e}")
        
        self.running = False
        logger.info("Service shutdown complete")


def main():
    """Main entry point."""
    try:
        service = AnomalyDetectorService()
        service.initialize()
        service.run()
    except Exception as e:
        logger.critical(f"Service failed to start: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
