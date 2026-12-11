import json
import random
from time import sleep
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
TOPIC = "campus/lab/esp32-01/telemetry"
DEVICE_ID = "esp32-01"

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=DEVICE_ID)
client.username_pw_set("esp32_node", "EspPass123")
client.connect(BROKER, 1883, 60)
client.loop_start()

seq = 0
print(f"[Virtual ESP32] Publishing to {TOPIC} every 5 seconds... (Ctrl+C to stop)")
try:
    while True:
        seq += 1
        data = {
            "device_id": DEVICE_ID,
            "temperature_c": round(random.uniform(24.5, 29.0), 2),
            "humidity_pct": round(random.uniform(48.0, 56.0), 2),
            "sequence": seq,
            "status": "ok"
        }
        payload = json.dumps(data)
        client.publish(TOPIC, payload, qos=0)
        print("Sent:", payload)
        sleep(5)
except KeyboardInterrupt:
    print("\n[Virtual ESP32] Stopped.")
finally:
    client.loop_stop()
    client.disconnect()
