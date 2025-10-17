import os, json, requests
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

BROKER = os.getenv("MQTT_BROKER", "broker")
PORT = int(os.getenv("MQTT_PORT", "1883"))
API  = os.getenv("API_BASE", "http://api:8000")

def on_connect(client, userdata, flags, rc, properties=None):
    print(f"Connected to MQTT broker with result code {rc}")
    # Subscribe to all three message types with appropriate QoS
    client.subscribe("sensors/+/debug", qos=0)      # QoS 0 - debug data
    client.subscribe("sensors/+/telemetry", qos=1)  # QoS 1 - telemetry
    client.subscribe("sensors/+/alerts", qos=2)     # QoS 2 - alerts
    print("Subscribed to debug (QoS 0), telemetry (QoS 1), and alerts (QoS 2)")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        device_id = msg.topic.split("/")[1]
        message_type = msg.topic.split("/")[2]  # debug, telemetry, or alerts
        
        print(f"[QoS {msg.qos}] Received {message_type} from {device_id}")
        
        # For telemetry messages, send to API
        if message_type == "telemetry":
            data = {
                "device_id": device_id,
                "ts": payload.get("ts") or datetime.now(timezone.utc).isoformat(),
                "temperature": float(payload.get("temperature", 0)),
                "humidity": float(payload.get("humidity", 0)),
                "status": payload.get("status"),
                "raw": payload,
            }
            response = requests.post(f"{API}/api/readings", json=data, timeout=3)
            print(f"  → Stored telemetry (status: {response.status_code})")
        
        # For alerts, send to API with special handling
        elif message_type == "alerts":
            data = {
                "device_id": device_id,
                "ts": payload.get("ts") or datetime.now(timezone.utc).isoformat(),
                "temperature": float(payload.get("temperature", 0)),
                "humidity": float(payload.get("humidity", 0)),
                "status": f"ALERT: {payload.get('message', 'Unknown')}",
                "raw": payload,
            }
            response = requests.post(f"{API}/api/readings", json=data, timeout=3)
            print(f"  → Stored ALERT (severity: {payload.get('severity')}, status: {response.status_code})")
        
        # For debug messages, just log them (don't store in DB)
        elif message_type == "debug":
            print(f"  → Debug info: uptime={payload.get('uptime_seconds')}s, "
                  f"battery={payload.get('battery_voltage'):.2f}V, "
                  f"rssi={payload.get('rssi_dbm')}dBm")
        
    except Exception as e:
        print(f"ingest error on {msg.topic}: {e}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, PORT)
print(f"Connecting to {BROKER}:{PORT}...")
client.loop_forever()