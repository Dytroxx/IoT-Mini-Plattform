# IoT Mini Platform - AI Agent Instructions

## Architecture Overview

This is a **polyglot microservices IoT platform** with 7 Docker services communicating via MQTT pub/sub and HTTP REST. 
Data flows: Simulator (C++) → MQTT Broker → Ingest (Python) → API (Python) → Database (PostgreSQL). 
The Gateway (.NET) provides commands and XML export. Web (Vue.js) provides the dashboard UI.

**Critical**: All services run in Docker containers and communicate via Docker service names (e.g., `http://api:8000`, not `localhost:8000`).

## Docker-First Development

### Rebuilding After Code Changes
Always rebuild the specific service container after editing code:
```bash
# Single service rebuild
docker-compose up --build <service-name> -d

# Example: After editing gateway C# code
docker-compose up --build gateway -d
```

**Why**: Docker copies files at build time. Changes to local files won't reflect in running containers until rebuild.

### Service Names in docker-compose.yml
- `broker` - Eclipse Mosquitto MQTT broker
- `db` - PostgreSQL 16 database  
- `api` - FastAPI REST API (port 8000)
- `ingest` - MQTT→HTTP bridge
- `gateway` - .NET 8 Gateway (port 8081)
- `simulator` - C++ sensor simulator
- `web` - Vue 3 + Vite dashboard (port 5173)

### Checking Logs & Debugging
```bash
# View real-time logs
docker logs -f iot-<service-name>

# Check if file exists in container
docker exec iot-<service> ls -la /app/<file>

# Verify service connectivity from within container
docker exec iot-web curl http://api:8000/healthz
```

## Gateway (.NET) Clean Architecture Pattern

The Gateway follows **Separation of Concerns** with extracted interfaces:

### Directory Structure
```
gateway/
├── Configuration/AppSettings.cs  # Environment variable loading
├── Models/Reading.cs             # Immutable DTOs (C# records)
├── Services/
│   ├── Interfaces/               # All service interfaces here
│   │   ├── IMqttService.cs
│   │   ├── IApiClient.cs
│   │   ├── IReadingService.cs
│   │   └── ICommandService.cs
│   ├── MqttService.cs           # MQTT client management
│   ├── ApiClient.cs             # HTTP client wrapper
│   ├── ReadingService.cs        # Business logic for readings
│   └── CommandService.cs        # Business logic for commands
├── Endpoints/
│   ├── ReadingEndpoints.cs      # GET /export.xml
│   └── CommandEndpoints.cs      # POST /command/{id}/{cmd}
└── Program.cs                   # Minimal DI setup (68 lines)
```

### Key Patterns
1. **Interfaces in Services/Interfaces/**: Always extract interfaces when adding new services
2. **Static extension methods for endpoints**: `MapReadingEndpoints()` pattern in `Endpoints/*.cs`
3. **Singleton DI for stateful services**: MQTT service maintains persistent connection
4. **HttpClient factory pattern**: Registered via `AddHttpClient<TInterface, TImplementation>()`

### Adding New Gateway Endpoints
```csharp
// 1. Create Endpoints/MyEndpoints.cs
public static class MyEndpoints
{
    public static void MapMyEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/my-route", Handler)
            .WithName("MyRoute")
            .WithTags("MyTag");
    }
}

// 2. Register in Program.cs
app.MapMyEndpoints();
```

## MQTT Communication Patterns

### QoS Level Showcase
The simulator demonstrates all three MQTT QoS levels with different message types:

- **QoS 0 (At most once)** - `sensors/{device_id}/debug`
  - Fire-and-forget delivery, may be lost
  - Used for: Diagnostic data (uptime, memory, battery voltage, RSSI)
  - Published every 2 seconds, not stored in database
  - Example: `{"type": "debug", "qos": 0, "uptime_seconds": 120, "battery_voltage": 3.7}`

- **QoS 1 (At least once)** - `sensors/{device_id}/telemetry`
  - Acknowledged delivery, may arrive multiple times
  - Used for: Regular sensor readings (temperature, humidity, pressure)
  - Published every 2 seconds, stored in database
  - Example: `{"type": "telemetry", "qos": 1, "temperature": 22.5, "humidity": 45.2}`

- **QoS 2 (Exactly once)** - `sensors/{device_id}/alerts`
  - Guaranteed single delivery via 4-way handshake
  - Used for: Critical alerts and threshold violations
  - Published when temperature > 23°C or every 10 cycles (20 seconds)
  - Example: `{"type": "alert", "qos": 2, "severity": "high", "message": "Temperature threshold exceeded"}`

### Topic Conventions
- **Debug**: `sensors/{device_id}/debug` (QoS 0, published by simulator, consumed by ingest, logged only)
- **Telemetry**: `sensors/{device_id}/telemetry` (QoS 1, published by simulator, consumed by ingest, stored in DB)
- **Alerts**: `sensors/{device_id}/alerts` (QoS 2, published by simulator, consumed by ingest, stored with ALERT status)
- **Commands**: `sensors/{device_id}/commands` (QoS 1, published by gateway, consumed by simulator)

### Paho MQTT C++ Usage (simulator/src/main.cpp)
**Critical**: `publish()` requires 5 parameters with explicit size:
```cpp
// Correct (use .c_str() and .size())
cli.publish(topic, payload.c_str(), payload.size(), 1, false);

// Wrong (missing size parameter)
cli.publish(topic, payload, 1, false);  // Compilation error
```

**QoS parameter** is the 4th argument (0, 1, or 2):
```cpp
cli.publish(topic, payload.c_str(), payload.size(), 0, false);  // QoS 0
cli.publish(topic, payload.c_str(), payload.size(), 1, false);  // QoS 1
cli.publish(topic, payload.c_str(), payload.size(), 2, false);  // QoS 2
```

### Python Paho MQTT Subscription (ingest/main.py)
Subscribe to multiple topics with different QoS levels:
```python
# In on_connect callback
client.subscribe("sensors/+/debug", qos=0)      # Match publisher QoS
client.subscribe("sensors/+/telemetry", qos=1)  # Reliable delivery
client.subscribe("sensors/+/alerts", qos=2)     # Guaranteed delivery

# Access QoS in message handler
def on_message(client, userdata, msg):
    print(f"[QoS {msg.qos}] Received from {msg.topic}")
```

### MQTTnet (.NET Gateway)
Persistent connection initialized in `Program.cs` via `await mqttService.InitializeAsync()` before app runs.

## Database Patterns

### SQL Parameter Syntax (api/app/main.py)
**Critical**: Use `cast(:param as jsonb)` for JSON parameters with psycopg (not `psycopg2`):
```python
# Correct
c.execute(text("... cast(:raw as jsonb)"), {"raw": json.dumps(data)})

# Wrong (old psycopg2 syntax)
c.execute(text("... :raw::jsonb"), {"raw": json.dumps(data)})
```

### Schema Conventions
- UUIDs for primary keys (`gen_random_uuid()`)
- `device_id TEXT` for natural keys with foreign key references
- `ts TIMESTAMPTZ` for all timestamps
- `raw JSONB` column for storing original message payload
- Index on `(device_id, ts DESC)` for efficient queries

## Web Development (Vue + Vite)

### Proxy Configuration
**Critical**: Vite proxy must use Docker service names when running in container:
```typescript
// vite.config.ts - correct for Docker
proxy: {
  '/api': { target: 'http://api:8000' },        // NOT localhost:8000
  '/command': { target: 'http://gateway:8081' } // NOT localhost:8081
}
```

### Entry Point Structure
Vite requires both:
1. **index.html** at project root with `<script type="module" src="/src/main.ts">`
2. **src/main.ts** that imports App.vue and calls `createApp(App).mount('#app')`

## Common Pitfalls & Solutions

### 1. "DATABASE_URL connection failed"
**Problem**: Database name in connection string doesn't match `POSTGRES_DB` in docker-compose.yml  
**Solution**: Ensure `DATABASE_URL: postgresql+psycopg://iot:iot@db:5432/iot-db` matches `POSTGRES_DB: iot-db`

### 2. "No module named 'paho'" or package not found
**Problem**: requirements.txt missing dependency  
**Solution**: Add to `requirements.txt` and rebuild: `docker-compose up --build <service> -d`

### 3. C++ Simulator won't build - "libpaho-mqttpp3-dev not found"
**Problem**: Wrong package name in Dockerfile  
**Solution**: Use `libpaho-mqttpp-dev` (no "3" in package name). Also need `libssl-dev` for OpenSSL.

### 4. Simulator compiles but crashes at runtime
**Problem**: Missing runtime libraries in final container stage  
**Solution**: Add `libpaho-mqttpp3-1 libpaho-mqtt1.3` to runtime stage (note: runtime packages DO have version numbers)

### 5. Web interface returns blank page
**Problem**: index.html or src/main.ts missing from container  
**Solution**: Rebuild web container after creating files: `docker-compose up --build web -d`

### 6. Vite proxy errors "ECONNREFUSED 127.0.0.1:8000"
**Problem**: Proxy targets using localhost instead of Docker service names  
**Solution**: Change to `http://api:8000` and `http://gateway:8081` in vite.config.ts

## Testing Data Flow End-to-End

```bash
# 1. Verify simulator is publishing
docker logs iot-simulator

# 2. Check MQTT broker received messages
docker logs iot-broker | grep telemetry

# 3. Verify ingest forwarded to API
docker logs iot-ingest

# 4. Query API for stored readings
curl http://localhost:8000/api/readings?limit=5

# 5. Test gateway XML export
curl http://localhost:8081/export.xml

# 6. Send device command
curl -X POST http://localhost:8081/command/sim-001/led_on

# 7. Access web dashboard
open http://localhost:5173
```

## Multi-Language Build Dependencies

### C++ (Simulator)
- **Build-time**: `g++ cmake libpaho-mqttpp-dev libssl-dev nlohmann-json3-dev`
- **Runtime**: `libpaho-mqttpp3-1 libpaho-mqtt1.3`

### Python (API & Ingest)
- **FastAPI**: `fastapi uvicorn[standard]`
- **Database**: `sqlalchemy psycopg` (note: psycopg not psycopg2)
- **MQTT**: `paho-mqtt`

### .NET (Gateway)
- **Packages**: `MQTTnet Swashbuckle.AspNetCore`
- **Target**: `net8.0`

### TypeScript (Web)
- **Framework**: `vue@latest` + `@vitejs/plugin-vue`
- **Build**: `vite` (runs dev server on port 5173)

## Environment Variables Pattern

Load from environment with fallback defaults:
```python
# Python
os.getenv("MQTT_BROKER", "broker")

# C++
std::getenv("MQTT_BROKER") ? std::getenv("MQTT_BROKER") : std::string("broker")

# C# (Gateway)
Environment.GetEnvironmentVariable("MQTT_BROKER") ?? "broker"
```

All service-to-service URLs use Docker service names: `http://api:8000`, `mqtt://broker:1883`
