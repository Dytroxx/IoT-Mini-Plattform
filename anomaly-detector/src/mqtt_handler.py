"""MQTT client for subscribing to telemetry and publishing anomalies."""
import logging
import json
from datetime import datetime, timezone
from typing import Callable, Optional
import paho.mqtt.client as mqtt
from detector import AnomalyDetector
from db_client import AnomalyDBClient


logger = logging.getLogger(__name__)


class AnomalyMQTTHandler:
    """MQTT handler for real-time anomaly detection."""
    
    def __init__(
        self, 
        broker: str,
        port: int,
        detector: AnomalyDetector,
        db_client: AnomalyDBClient,
        retrain_callback: Optional[Callable] = None,
        retrain_interval: int = 500
    ):
        """
        Initialize MQTT handler.
        
        Args:
            broker: MQTT broker hostname
            port: MQTT broker port
            detector: Trained anomaly detector instance
            db_client: Database client for storing anomalies
            retrain_callback: Optional callback for model retraining
            retrain_interval: Number of messages before retraining
        """
        self.broker = broker
        self.port = port
        self.detector = detector
        self.db_client = db_client
        self.retrain_callback = retrain_callback
        self.retrain_interval = retrain_interval
        
        self.client = mqtt.Client(client_id="anomaly-detector", protocol=mqtt.MQTTv5)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect
        
        self.message_count = 0
        self.anomaly_count = 0
    
    def _on_connect(self, client, userdata, flags, rc, properties=None):
        """Callback when MQTT connection is established."""
        if rc == 0:
            logger.info(f"Connected to MQTT broker {self.broker}:{self.port}")
            # Subscribe to telemetry topic
            client.subscribe("sensors/+/telemetry", qos=1)
            logger.info("Subscribed to sensors/+/telemetry")
        else:
            logger.error(f"Connection failed with code {rc}")
    
    def _on_disconnect(self, client, userdata, rc, properties=None):
        """Callback when MQTT connection is lost."""
        if rc != 0:
            logger.warning(f"Unexpected disconnect (code {rc}), will auto-reconnect")
    
    def _on_message(self, client, userdata, msg):
        """
        Callback when MQTT message is received.
        
        Processes telemetry data, detects anomalies, and publishes/stores results.
        """
        try:
            # Parse message
            payload = json.loads(msg.payload.decode())
            device_id = msg.topic.split("/")[1]
            self.message_count += 1
            
            logger.debug(f"[{self.message_count}] Received from {device_id}: {payload}")
            
            # Extract features
            reading = {
                'temperature': payload.get('temperature'),
                'humidity': payload.get('humidity'),
                'pressure': payload.get('pressure', 1013.25)  # Default pressure
            }
            
            # Skip if missing required features
            if reading['temperature'] is None or reading['humidity'] is None:
                logger.warning(f"Skipping message with missing features from {device_id}")
                return
            
            # Detect anomaly
            is_anomaly, score = self.detector.predict(reading)
            
            if is_anomaly:
                self.anomaly_count += 1
                logger.warning(
                    f"⚠️  ANOMALY DETECTED [{self.anomaly_count}] - "
                    f"Device: {device_id}, Score: {score:.4f}, "
                    f"Temp: {reading['temperature']:.2f}°C, "
                    f"Humidity: {reading['humidity']:.2f}%"
                )
                
                # Prepare anomaly data
                timestamp = payload.get('ts') or datetime.now(timezone.utc).isoformat()
                anomaly_data = {
                    "device_id": device_id,
                    "timestamp": timestamp,
                    "anomaly_score": score,
                    "features": reading,
                    "message": f"Anomaly detected: score {score:.4f}",
                    "qos": msg.qos
                }
                
                # Publish to anomalies topic (QoS 2 for critical messages)
                anomaly_topic = f"anomalies/{device_id}"
                client.publish(
                    anomaly_topic, 
                    json.dumps(anomaly_data), 
                    qos=2
                )
                logger.info(f"Published anomaly to {anomaly_topic}")
                
                # Store in database
                try:
                    self.db_client.store_anomaly(
                        device_id=device_id,
                        timestamp=timestamp,
                        score=score,
                        features=reading,
                        raw=payload
                    )
                except Exception as e:
                    logger.error(f"Failed to store anomaly in database: {e}")
            
            # Check if retraining is needed
            if (self.retrain_callback and 
                self.message_count % self.retrain_interval == 0):
                logger.info(
                    f"Retraining threshold reached ({self.message_count} messages)"
                )
                try:
                    self.retrain_callback()
                except Exception as e:
                    logger.error(f"Retraining failed: {e}")
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in message: {e}")
        except Exception as e:
            logger.error(f"Error processing message from {msg.topic}: {e}", exc_info=True)
    
    def connect(self) -> None:
        """Connect to MQTT broker."""
        logger.info(f"Connecting to MQTT broker at {self.broker}:{self.port}...")
        self.client.connect(self.broker, self.port, keepalive=60)
    
    def loop_forever(self) -> None:
        """Start MQTT client loop (blocking)."""
        logger.info("Starting MQTT loop...")
        self.client.loop_forever()
    
    def disconnect(self) -> None:
        """Disconnect from MQTT broker."""
        self.client.disconnect()
        logger.info("Disconnected from MQTT broker")
    
    def get_stats(self) -> dict:
        """Get handler statistics."""
        return {
            "messages_processed": self.message_count,
            "anomalies_detected": self.anomaly_count,
            "anomaly_rate": (
                self.anomaly_count / self.message_count 
                if self.message_count > 0 else 0
            )
        }
