# IoT Mini Platform

A complete IoT platform demonstrating end-to-end sensor data collection, storage, and visualization using microservices architecture.

## Architecture Overview

```mermaid
graph TB
    subgraph "IoT Devices"
        SIM[Simulator<br/>C++]
    end
    
    subgraph "Message Broker"
        MQTT[Mosquitto MQTT<br/>Port 1883]
    end
    
    subgraph "Backend Services"
        INGEST[Ingest Service<br/>Python]
        API[FastAPI<br/>Port 8000]
        GATEWAY[Gateway<br/>.NET 8<br/>Port 8081]
    end
    
    subgraph "Data Storage"
        DB[(PostgreSQL<br/>Port 5432)]
    end
    
    subgraph "Frontend"
        WEB[Vue.js Web App<br/>Port 5173]
    end
    
    SIM -->|MQTT Publish<br/>sensors/+/telemetry| MQTT
    MQTT -->|MQTT Subscribe| INGEST
    MQTT -->|MQTT Subscribe| GATEWAY
    INGEST -->|HTTP POST<br/>/api/readings| API
    API -->|SQL| DB
    WEB -->|HTTP GET<br/>/api/readings| API
    WEB -->|HTTP POST<br/>/command/:id/:cmd| GATEWAY
    GATEWAY -->|HTTP GET<br/>/api/readings| API
    GATEWAY -->|MQTT Publish<br/>sensors/+/commands| MQTT
    GATEWAY -->|XML Export| WEB
    
    style SIM fill:#e1f5ff
    style MQTT fill:#ffe1e1
    style INGEST fill:#fff4e1
    style API fill:#fff4e1
    style GATEWAY fill:#e1ffe1
    style DB fill:#f0e1ff
    style WEB fill:#e1ffe1
```

## Data Flow

```mermaid
sequenceDiagram
    participant Simulator
    participant MQTT Broker
    participant Ingest
    participant API
    participant Database
    participant Web Dashboard
    participant Gateway
    
    Note over Simulator: Every 2 seconds
    Simulator->>MQTT Broker: PUBLISH sensors/sim-001/telemetry<br/>{temp, humidity, status}
    MQTT Broker->>Ingest: Message delivered (QoS 1)
    
    Ingest->>Ingest: Parse JSON payload<br/>Add timestamp if missing
    Ingest->>API: POST /api/readings<br/>{device_id, ts, temp, humidity}
    
    API->>Database: INSERT INTO devices (if new)
    API->>Database: INSERT INTO readings
    API-->>Ingest: 200 OK
    
    Note over Web Dashboard: User opens dashboard
    Web Dashboard->>API: GET /api/readings?limit=50
    API->>Database: SELECT readings ORDER BY ts DESC
    Database-->>API: Return rows
    API-->>Web Dashboard: JSON response
    
    Note over Web Dashboard: User sends command
    Web Dashboard->>Gateway: POST /command/sim-001/led_on
    Gateway->>MQTT Broker: PUBLISH sensors/sim-001/commands<br/>{"command": "led_on"}
    MQTT Broker->>Simulator: Command delivered
    Gateway-->>Web Dashboard: 200 OK
    
    Note over Web Dashboard: User exports data
    Web Dashboard->>Gateway: GET /export.xml
    Gateway->>API: GET /api/readings?limit=50
    API->>Database: SELECT readings
    Database-->>API: Return rows
    API-->>Gateway: JSON response
    Gateway->>Gateway: Convert to XML
    Gateway-->>Web Dashboard: XML document
```

## Components

### 1. Simulator (C++)
**Technology:** C++17, Paho MQTT C++, nlohmann/json

**Purpose:** Simulates IoT sensor devices publishing telemetry data

**Key Features:**
- Publishes temperature and humidity readings every 2 seconds
- Uses normal distribution for realistic sensor variation (22°C ±0.5°, 45% ±2%)
- MQTT QoS 1 (at least once delivery)
- Configurable via environment variables (`DEVICE_ID`, `MQTT_BROKER`)

**Topic:** `sensors/{device_id}/telemetry`

---

### 2. MQTT Broker (Eclipse Mosquitto)
**Technology:** Eclipse Mosquitto 2.0

**Purpose:** Message broker for pub/sub communication

**Configuration:**
- Port 1883 (MQTT)
- Port 9001 (WebSocket - configured but not used)
- Anonymous connections allowed
- Persistent message storage

**File:** `mosquitto/mosquitto.conf`

---

### 3. Ingest Service (Python)
**Technology:** Python 3.11, Paho MQTT, Requests

**Purpose:** Subscribes to MQTT telemetry and forwards to REST API

**Key Features:**
- Subscribes to `sensors/+/telemetry` (wildcard for all devices)
- Extracts device ID from topic path
- Adds timestamp if not present
- Posts data to API via HTTP

**Error Handling:** Logs errors but continues processing

---

### 4. API (FastAPI)
**Technology:** Python 3.11, FastAPI, SQLAlchemy, PostgreSQL (psycopg)

**Purpose:** REST API for data storage and retrieval

**Endpoints:**
- `GET /healthz` - Health check
- `GET /api/readings?device_id=&limit=` - Query readings
- `POST /api/readings` - Store new reading

**Features:**
- CORS enabled for browser access
- Automatic device registration on first reading
- Connection pooling (pool_size=5, max_overflow=10)

---

### 5. Database (PostgreSQL)
**Technology:** PostgreSQL 16

**Purpose:** Persistent storage for devices and readings

**Schema:**
```sql
-- Devices table
CREATE TABLE devices (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    device_id TEXT UNIQUE NOT NULL,
    name TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Readings table
CREATE TABLE readings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    device_id TEXT NOT NULL REFERENCES devices(device_id),
    ts TIMESTAMPTZ NOT NULL,
    temperature NUMERIC,
    humidity NUMERIC,
    status TEXT,
    raw JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Index for efficient queries
CREATE INDEX idx_readings_device_ts ON readings(device_id, ts DESC);
```

**Initialization:** `db/init.sql` runs on first container startup

---

### 6. Gateway (.NET)
**Technology:** ASP.NET Core 8.0, MQTTnet

**Purpose:** Additional services including XML export and command dispatch

**Endpoints:**
- `GET /export.xml` - Export readings as XML
- `POST /command/{deviceId}/{cmd}` - Send command to device via MQTT

**Features:**
- Publishes commands to `sensors/{device_id}/commands`
- Fetches data from API and transforms to XML
- MQTT client always connected

---

### 7. Web Dashboard (Vue.js)
**Technology:** Vue 3, Vite, TypeScript

**Purpose:** User interface for monitoring and control

**Features:**
- Real-time reading display (manual refresh)
- Device command dispatch (led_on, led_off)
- Vite proxy for API/Gateway communication

**Ports:**
- Development server: 5173
- Proxies:
  - `/api/*` → `http://localhost:8000`
  - `/export.xml` → `http://localhost:8081`
  - `/command/*` → `http://localhost:8081`

---

## Technology Stack Summary

| Component | Language/Framework | Key Libraries |
|-----------|-------------------|---------------|
| Simulator | C++17 | Paho MQTT C++, nlohmann/json |
| Broker | - | Eclipse Mosquitto 2.0 |
| Ingest | Python 3.11 | paho-mqtt, requests |
| API | Python 3.11 | FastAPI, SQLAlchemy, psycopg |
| Database | SQL | PostgreSQL 16 |
| Gateway | C# / .NET 8 | ASP.NET Core, MQTTnet |
| Web | TypeScript/JavaScript | Vue 3, Vite |

---

## Getting Started

### Prerequisites
- Docker & Docker Compose
- Ports available: 1883, 5432, 8000, 8081, 5173, 9001

### Quick Start

1. **Clone the repository** (if not already done)

2. **Start all services:**
   ```bash
   docker-compose up --build
   ```

3. **Access the platform:**
   - **Web Dashboard:** http://localhost:5173
   - **API Documentation:** http://localhost:8000/docs
   - **XML Export:** http://localhost:8081/export.xml

4. **Verify data flow:**
   ```bash
   # Check recent readings
   curl http://localhost:8000/api/readings?limit=5
   
   # Send a command
   curl -X POST http://localhost:8081/command/sim-001/led_on
   
   # Export as XML
   curl http://localhost:8081/export.xml
   ```

### Environment Variables

Create a `.env` file or modify `docker-compose.yml`:

```env
# Database
POSTGRES_USER=iot
POSTGRES_PASSWORD=iot
POSTGRES_DB=iot-db

# Simulator
DEVICE_ID=sim-001
MQTT_BROKER=broker
MQTT_PORT=1883

# API
DATABASE_URL=postgresql+psycopg://iot:iot@db:5432/iot-db
```

---

## Development

### Project Structure

```
IoT-Mini-Plattform/
├── api/                    # FastAPI backend
│   ├── app/
│   │   ├── main.py        # API endpoints
│   │   └── db.py          # Database connection
│   ├── Dockerfile
│   └── requirements.txt
├── db/
│   └── init.sql           # Database schema
├── gateway/               # .NET Gateway service
│   ├── Program.cs
│   ├── gateway.csproj
│   └── Dockerfile
├── ingest/                # MQTT to HTTP bridge
│   ├── main.py
│   ├── Dockerfile
│   └── requirements.txt
├── mosquitto/
│   └── mosquitto.conf     # MQTT broker config
├── simulator/             # C++ sensor simulator
│   ├── src/
│   │   └── main.cpp
│   ├── CMakeLists.txt
│   └── Dockerfile
├── web/                   # Vue.js frontend
│   ├── src/
│   ├── App.vue
│   ├── vite.config.ts
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml     # Orchestration
└── README.md
```

### Running Individual Services

```bash
# Start only database and broker
docker-compose up db broker

# Rebuild specific service
docker-compose up --build api

# View logs
docker-compose logs -f simulator
docker-compose logs --tail=50 ingest

# Stop all services
docker-compose down

# Remove volumes (clean database)
docker-compose down -v
```

---

## MQTT Topics

| Topic | Publisher | Subscriber | Purpose |
|-------|-----------|------------|---------|
| `sensors/{device_id}/telemetry` | Simulator | Ingest | Sensor data (temp, humidity) |
| `sensors/{device_id}/commands` | Gateway | Simulator | Device commands |

### Message Format

**Telemetry (JSON):**
```json
{
  "ts": "2025-10-17T12:00:00Z",
  "temperature": 22.5,
  "humidity": 45.2,
  "status": "ok"
}
```

**Command (JSON):**
```json
{
  "command": "led_on"
}
```

---

## API Endpoints

### GET `/api/readings`
Query sensor readings with optional filtering.

**Query Parameters:**
- `device_id` (optional) - Filter by device
- `limit` (optional, default: 50) - Max results

**Response:**
```json
[
  {
    "device_id": "sim-001",
    "ts": "2025-10-17T12:00:00Z",
    "temperature": 22.5,
    "humidity": 45.2,
    "status": "ok"
  }
]
```

### POST `/api/readings`
Store a new sensor reading.

**Request Body:**
```json
{
  "device_id": "sim-001",
  "ts": "2025-10-17T12:00:00Z",
  "temperature": 22.5,
  "humidity": 45.2,
  "status": "ok",
  "raw": {}
}
```

### POST `/command/{deviceId}/{cmd}`
Send command to device via MQTT.

**Example:**
```bash
curl -X POST http://localhost:8081/command/sim-001/led_on
```

### GET `/export.xml`
Export readings as XML document.

**Response:**
```xml
<readings>
  <reading device_id="sim-001" ts="2025-10-17T12:00:00Z">
    <temperature>22.5</temperature>
    <humidity>45.2</humidity>
    <status>ok</status>
  </reading>
</readings>
```

---

## Troubleshooting

### No data in database
1. Check simulator is running: `docker logs iot-simulator`
2. Verify MQTT broker: `docker logs iot-broker | grep sim-001`
3. Check ingest service: `docker logs iot-ingest`
4. Verify API: `curl http://localhost:8000/healthz`

### Cannot connect to services
1. Ensure all containers are running: `docker ps`
2. Check port conflicts: `lsof -i :8000` (macOS/Linux)
3. Restart services: `docker-compose restart`

### Database connection errors
1. Check DATABASE_URL in docker-compose.yml
2. Verify database is running: `docker logs iot-db`
3. Reset database: `docker-compose down -v && docker-compose up -d db`

---

## License

This project is for educational and demonstration purposes.

---

## Future Enhancements

- [ ] Authentication & Authorization
- [ ] Real-time WebSocket updates
- [ ] Data aggregation & analytics
- [ ] Device management UI
- [ ] Alert/notification system
- [ ] Time-series data visualization
- [ ] Multi-tenant support
- [ ] Data retention policies
- [ ] TLS/SSL for MQTT
- [ ] Kubernetes deployment manifests
