"""PostgreSQL database client for anomaly detector."""
import logging
import json
import time
from typing import Optional
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError


logger = logging.getLogger(__name__)


class AnomalyDBClient:
    """PostgreSQL client for fetching training data and storing anomalies."""
    
    def __init__(self, database_url: str, retry_delay: int = 5, max_retries: int = 5):
        """
        Initialize database client with connection retry logic.
        
        Args:
            database_url: PostgreSQL connection string
            retry_delay: Seconds to wait between retries
            max_retries: Maximum connection retry attempts
        """
        self.database_url = database_url
        self.retry_delay = retry_delay
        self.max_retries = max_retries
        self.engine = None
        self._connect()
    
    def _connect(self) -> None:
        """Establish database connection with retry logic."""
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"Connecting to database (attempt {attempt}/{self.max_retries})...")
                self.engine = create_engine(self.database_url, pool_pre_ping=True)
                
                # Test connection
                with self.engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                
                logger.info("Database connection established")
                return
                
            except OperationalError as e:
                logger.warning(f"Connection failed: {e}")
                if attempt < self.max_retries:
                    logger.info(f"Retrying in {self.retry_delay} seconds...")
                    time.sleep(self.retry_delay)
                else:
                    raise RuntimeError(f"Failed to connect to database after {self.max_retries} attempts")
    
    def fetch_training_data(self, limit: int = 100) -> pd.DataFrame:
        """
        Fetch recent readings for model training.
        
        Args:
            limit: Maximum number of readings to fetch
        
        Returns:
            DataFrame with columns: temperature, humidity, pressure
        
        Raises:
            RuntimeError: If database query fails
        """
        query = text("""
            SELECT 
                (raw->>'temperature')::float as temperature,
                (raw->>'humidity')::float as humidity,
                COALESCE((raw->>'pressure')::float, 1013.25) as pressure
            FROM readings 
            WHERE raw->>'temperature' IS NOT NULL
              AND raw->>'humidity' IS NOT NULL
            ORDER BY ts DESC 
            LIMIT :limit
        """)
        
        try:
            with self.engine.connect() as conn:
                df = pd.read_sql(query, conn, params={"limit": limit})
            
            logger.info(f"Fetched {len(df)} readings for training")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch training data: {e}")
            raise RuntimeError(f"Database query failed: {e}")
    
    def store_anomaly(
        self, 
        device_id: str, 
        timestamp: str, 
        score: float, 
        features: dict, 
        raw: dict
    ) -> None:
        """
        Insert anomaly record into database.
        
        Args:
            device_id: Device identifier
            timestamp: ISO format timestamp
            score: Anomaly score from model
            features: Extracted features dict (temp, humidity, pressure)
            raw: Original MQTT message payload
        
        Raises:
            RuntimeError: If database insert fails
        """
        query = text("""
            INSERT INTO anomalies (device_id, ts, anomaly_score, features, raw)
            VALUES (:device_id, :ts, :score, cast(:features as jsonb), cast(:raw as jsonb))
        """)
        
        try:
            with self.engine.connect() as conn:
                conn.execute(query, {
                    "device_id": device_id,
                    "ts": timestamp,
                    "score": score,
                    "features": json.dumps(features),
                    "raw": json.dumps(raw)
                })
                conn.commit()
            
            logger.info(f"Stored anomaly for {device_id} (score: {score:.4f})")
            
        except Exception as e:
            logger.error(f"Failed to store anomaly: {e}")
            raise RuntimeError(f"Database insert failed: {e}")
    
    def get_reading_count(self) -> int:
        """
        Get total number of readings in database.
        
        Returns:
            Count of readings
        """
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT COUNT(*) FROM readings"))
                count = result.scalar()
            return count
        except Exception as e:
            logger.error(f"Failed to get reading count: {e}")
            return 0
