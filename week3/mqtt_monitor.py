import json
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
TOPIC = "campus/lab/+/telemetry"

def on_connect(client, userdata, flags, reason_code, properties):
    print(f"[Gateway] Connected to Broker (code: {reason_code}) | Subscribed to: {TOPIC}")
    client.subscribe(TOPIC, qos=0)

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        # التحقق من وجود الحقول الأساسية وصحة أنواعها (اختبار جودة البيانات)
        if "device_id" not in payload or "temperature_c" not in payload:
            print(f"[WARNING] Missing required fields on {msg.topic}: {payload}")
            return
        temp = float(payload["temperature_c"])
        print(f"[TELEMETRY] {msg.topic} -> Device: {payload['device_id']} | Temp: {temp}°C | Hum: {payload.get('humidity_pct', 'N/A')}% | Seq: {payload.get('sequence', '-')}")
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f"[ERROR] Invalid/Malformed payload on {msg.topic}: {exc}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="pi-gateway-monitor")
client.on_connect = on_connect
client.on_message = on_message
client.username_pw_set("pi_gateway", "EdgePass123")
client.connect(BROKER, 1883, 60)

try:
    client.loop_forever()
except KeyboardInterrupt:
    print("\n[Gateway] Stopped.")
    client.disconnect()
