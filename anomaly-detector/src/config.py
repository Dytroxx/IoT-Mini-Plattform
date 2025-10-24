"""Configuration management for Anomaly Detector Service."""
import os


class Config:
    """Environment variable configuration with fallback defaults."""
    
    def __init__(self):
        self.mqtt_broker = os.getenv("MQTT_BROKER", "broker")
        self.mqtt_port = int(os.getenv("MQTT_PORT", "1883"))
        self.database_url = os.getenv(
            "DATABASE_URL", 
            "postgresql+psycopg://iot:iot@db:5432/iot-db"
        )
        self.detection_window = int(os.getenv("DETECTION_WINDOW", "100"))
        self.contamination = float(os.getenv("CONTAMINATION", "0.1"))
        self.retrain_interval = int(os.getenv("RETRAIN_INTERVAL", "500"))
        self.model_path = "/app/models/isolation_forest.pkl"
    
    def __repr__(self):
        return (
            f"Config(broker={self.mqtt_broker}:{self.mqtt_port}, "
            f"db={self.database_url.split('@')[-1]}, "
            f"window={self.detection_window}, "
            f"contamination={self.contamination})"
        )
