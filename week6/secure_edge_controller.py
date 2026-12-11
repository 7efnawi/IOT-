import csv
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path
import paho.mqtt.client as mqtt
from gpiozero import Device, OutputDevice
from gpiozero.pins.mock import MockFactory

Device.pin_factory = MockFactory()
fan_driver = OutputDevice(17)

BROKER = "127.0.0.1"
SUB_TOPIC = "campus/lab/+/telemetry"
FAN_STATE_TOPIC = "campus/lab/actuator/fan/state"
ENERGY_TOPIC = "campus/lab/energy"

ON_THRESHOLD = 28.0
OFF_THRESHOLD = 26.0
fan_on = False

prev_power_w = 0.0
prev_time = time.time()
cumulative_energy_wh = 0.0

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "energy_log.csv"
CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
with open(CSV_PATH, "w", newline="") as f:
    csv.writer(f).writerow(["timestamp", "temp_c", "fan_state", "voltage_V", "current_A", "power_W", "cumulative_energy_Wh"])

def read_ina219_sim(is_fan_running):
    bus_voltage_v = round(random.uniform(11.95, 12.05), 3)
    current_ma = round(random.uniform(175.0, 185.0), 2) if is_fan_running else round(random.uniform(4.5, 5.5), 2)
    power_mw = bus_voltage_v * current_ma
    return bus_voltage_v, current_ma, power_mw

def on_connect(client, userdata, flags, reason_code, properties):
    print(f"[Edge Controller] Connected ({reason_code}) | Listening on {SUB_TOPIC}")
    client.subscribe(SUB_TOPIC)

def on_message(client, userdata, msg):
    global fan_on, prev_power_w, prev_time, cumulative_energy_wh
    try:
        data = json.loads(msg.payload.decode("utf-8"))
        temp_c = float(data["temperature_c"])

        if not fan_on and temp_c >= ON_THRESHOLD:
            fan_on = True
            fan_driver.on()
        elif fan_on and temp_c < OFF_THRESHOLD:
            fan_on = False
            fan_driver.off()

        state_str = "ON" if fan_on else "OFF"

        now = time.time()
        delta_t_h = (now - prev_time) / 3600.0
        v_bus, i_ma, p_mw = read_ina219_sim(fan_on)
        i_amp = i_ma / 1000.0
        p_watt = p_mw / 1000.0

        cumulative_energy_wh += ((prev_power_w + p_watt) / 2.0) * delta_t_h
        prev_power_w = p_watt
        prev_time = now

        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")

        with open(CSV_PATH, "a", newline="") as f:
            csv.writer(f).writerow([ts, temp_c, state_str, v_bus, round(i_amp, 4), round(p_watt, 4), round(cumulative_energy_wh, 6)])

        client.publish(FAN_STATE_TOPIC, json.dumps({"timestamp": ts, "actuator": "dc_fan", "state": state_str, "gpio_pin": 17}))
        client.publish(ENERGY_TOPIC, json.dumps({"timestamp": ts, "voltage_V": v_bus, "current_A": round(i_amp, 4), "power_W": round(p_watt, 4), "energy_Wh": round(cumulative_energy_wh, 6)}))

        print(f"[EDGE] Temp={temp_c:5.2f}°C -> Fan={state_str:3s} (GPIO17={fan_driver.value}) | V={v_bus}V | P={p_watt:.3f}W | Total={cumulative_energy_wh:.6f} Wh")
    except Exception as exc:
        print("[ERROR]", exc)

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="pi-edge-controller")
client.on_connect = on_connect
client.on_message = on_message
client.username_pw_set("pi_gateway", "EdgePass123")
client.connect(BROKER, 1883, 60)

try:
    client.loop_forever()
except KeyboardInterrupt:
    print(f"\n[Edge Controller] Stopped. Energy log saved to {CSV_PATH}")
    fan_driver.off()
    client.disconnect()
