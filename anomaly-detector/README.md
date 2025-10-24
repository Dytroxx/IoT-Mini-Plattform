# Anomaly Detector Service

ML-based anomaly detection service for IoT telemetry data using Isolation Forest algorithm.

## Features

- **Real-time Detection**: Analyzes MQTT telemetry messages as they arrive
- **Isolation Forest**: Unsupervised learning algorithm for anomaly detection
- **Auto-Retraining**: Automatically retrains model every 500 readings
- **Persistence**: Saves trained models to disk for fast startup
- **Dual Output**: Publishes anomalies to MQTT and stores in PostgreSQL

## Architecture

```
MQTT (sensors/+/telemetry) 
    ↓
Feature Extraction (temp, humidity, pressure)
    ↓
Isolation Forest Prediction
    ↓ (if anomaly)
    ├→ MQTT Publish (anomalies/{device_id})
    └→ Database Insert (anomalies table)
```

## Environment Variables

- `MQTT_BROKER`: MQTT broker hostname (default: `broker`)
- `DATABASE_URL`: PostgreSQL connection string
- `DETECTION_WINDOW`: Number of readings for initial training (default: `100`)
- `CONTAMINATION`: Expected anomaly ratio (default: `0.1`)

## Building & Running

```bash
# Build service
docker-compose build anomaly-detector

# Start service
docker-compose up -d anomaly-detector

# View logs
docker logs -f iot-anomaly-detector

# Monitor anomalies topic
docker exec -it iot-broker mosquitto_sub -t "anomalies/#" -v
```

## Model Details

- **Algorithm**: Isolation Forest (sklearn.ensemble.IsolationForest)
- **Features**: `temperature`, `humidity`, `pressure`
- **Contamination**: 10% (configurable)
- **Persistence**: `/app/models/isolation_forest.pkl`
