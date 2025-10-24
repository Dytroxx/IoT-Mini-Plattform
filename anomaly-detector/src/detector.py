"""Anomaly detection using Isolation Forest algorithm."""
import logging
import pickle
import os
from typing import Tuple, Optional
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Isolation Forest-based anomaly detector for IoT telemetry data."""
    
    def __init__(self, contamination: float = 0.1):
        """
        Initialize Isolation Forest model.
        
        Args:
            contamination: Expected proportion of outliers (0.0 to 0.5)
        """
        self.contamination = contamination
        self.model = IsolationForest(
            contamination=contamination,
            random_state=42,
            n_estimators=100,
            max_samples='auto',
            bootstrap=False
        )
        self.is_trained = False
        self.training_count = 0
        logger.info(f"Initialized Isolation Forest with contamination={contamination}")
    
    def train(self, data: pd.DataFrame) -> None:
        """
        Train model on historical data.
        
        Args:
            data: DataFrame with columns: temperature, humidity, pressure
        
        Raises:
            ValueError: If data is invalid or insufficient
        """
        required_columns = ['temperature', 'humidity', 'pressure']
        
        # Validate data
        if data.empty:
            raise ValueError("Training data is empty")
        
        missing_cols = set(required_columns) - set(data.columns)
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")
        
        # Remove rows with NaN values
        data_clean = data[required_columns].dropna()
        
        if len(data_clean) < 10:
            raise ValueError(f"Insufficient training data: {len(data_clean)} rows (need at least 10)")
        
        # Train model
        logger.info(f"Training Isolation Forest on {len(data_clean)} samples...")
        self.model.fit(data_clean)
        self.is_trained = True
        self.training_count += 1
        
        logger.info(f"Training completed (iteration #{self.training_count})")
    
    def predict(self, reading: dict) -> Tuple[bool, float]:
        """
        Predict if reading is an anomaly.
        
        Args:
            reading: Dict with keys: temperature, humidity, pressure
        
        Returns:
            Tuple of (is_anomaly: bool, anomaly_score: float)
            - is_anomaly: True if anomaly detected
            - anomaly_score: -1 (anomaly) to 1 (normal)
        
        Raises:
            RuntimeError: If model is not trained yet
            ValueError: If reading is missing required features
        """
        if not self.is_trained:
            raise RuntimeError("Model must be trained before prediction")
        
        # Extract features
        try:
            features = np.array([[
                float(reading['temperature']),
                float(reading['humidity']),
                float(reading['pressure'])
            ]])
        except KeyError as e:
            raise ValueError(f"Missing feature in reading: {e}")
        except (TypeError, ValueError) as e:
            raise ValueError(f"Invalid feature value: {e}")
        
        # Predict
        prediction = self.model.predict(features)[0]  # 1 = normal, -1 = anomaly
        score = self.model.score_samples(features)[0]  # Lower = more anomalous
        
        is_anomaly = (prediction == -1)
        
        return is_anomaly, float(score)
    
    def save_model(self, path: str) -> None:
        """
        Persist trained model to disk.
        
        Args:
            path: File path for saving model (.pkl)
        
        Raises:
            RuntimeError: If model is not trained yet
        """
        if not self.is_trained:
            raise RuntimeError("Cannot save untrained model")
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        # Save model and metadata
        model_data = {
            'model': self.model,
            'contamination': self.contamination,
            'training_count': self.training_count
        }
        
        with open(path, 'wb') as f:
            pickle.dump(model_data, f)
        
        logger.info(f"Model saved to {path}")
    
    def load_model(self, path: str) -> None:
        """
        Load pre-trained model from disk.
        
        Args:
            path: File path of saved model (.pkl)
        
        Raises:
            FileNotFoundError: If model file doesn't exist
            ValueError: If model file is corrupted
        """
        if not os.path.exists(path):
            raise FileNotFoundError(f"Model file not found: {path}")
        
        try:
            with open(path, 'rb') as f:
                model_data = pickle.load(f)
            
            self.model = model_data['model']
            self.contamination = model_data['contamination']
            self.training_count = model_data.get('training_count', 0)
            self.is_trained = True
            
            logger.info(
                f"Model loaded from {path} "
                f"(training iterations: {self.training_count})"
            )
        except Exception as e:
            raise ValueError(f"Failed to load model: {e}")
