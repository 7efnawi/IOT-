import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "telemetry.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
BROKER = "127.0.0.1"
TOPIC = "campus/lab/+/telemetry"

con = sqlite3.connect(DB_PATH, check_same_thread=False)
con.execute("""
CREATE TABLE IF NOT EXISTS measurements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    received_at TEXT NOT NULL,
    device_id TEXT NOT NULL,
    topic TEXT NOT NULL,
    temperature_c REAL,
    humidity_pct REAL,
    sequence_no INTEGER
)
""")
con.commit()

def on_connect(client, userdata, flags, reason_code, properties):
    print(f"[Logger] Connected to Broker ({reason_code}) | Logging to {DB_PATH}")
    client.subscribe(TOPIC)

def on_message(client, userdata, msg):
    try:
        d = json.loads(msg.payload.decode("utf-8"))
        device = str(d["device_id"])
        temp = float(d["temperature_c"])
        hum = float(d["humidity_pct"])
        seq = int(d.get("sequence", 0))
        received = datetime.now(timezone.utc).isoformat(timespec="seconds")

        con.execute(
            "INSERT INTO measurements (received_at, device_id, topic, temperature_c, humidity_pct, sequence_no) VALUES (?, ?, ?, ?, ?, ?)",
            (received, device, msg.topic, temp, hum, seq)
        )
        con.commit()
        print(f"[SAVED] {received} | {device} | Temp={temp}°C | Hum={hum}% | Seq={seq}")
    except (KeyError, ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"[REJECTED] Invalid message on {msg.topic}: {exc}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="pi-sqlite-logger")
client.on_connect = on_connect
client.on_message = on_message
client.username_pw_set("pi_gateway", "EdgePass123")
client.connect(BROKER, 1883, 60)

try:
    client.loop_forever()
except KeyboardInterrupt:
    print("\n[Logger] Closing database and stopping...")
finally:
    con.close()
    client.disconnect()
