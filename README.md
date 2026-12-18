# 🌐 IoT Architecture & Protocols Lab

An end-to-end IoT simulation and edge-gateway lab: GPIO/sensor simulation, UART, MQTT telemetry, SQLite persistence, hysteresis fan control with energy metering, authenticated MQTT, and a live web dashboard — all launchable with one click on Windows.

## ✨ Highlights

- **Full device-to-dashboard path** — simulated ESP32 publishes telemetry over MQTT → gateway validates → SQLite logger persists → live dashboard displays
- **Edge control loop** — hysteresis thermostat logic (fan ON ≥ 28°C, OFF < 26°C) with INA219 energy metering to CSV
- **Secured MQTT** — authenticated publishers/controllers with per-client credentials, after starting unauthenticated in earlier weeks
- **Hardware, simulated and real** — mock GPIO/I2C/SPI sensors in Python, plus a real ESP32 + DHT22 Arduino sketch
- **Zero-setup fallback** — built-in local MQTT broker and dashboard if Mosquitto/Node-RED aren't installed

## 🛠 Tech Stack

Python · MQTT (Mosquitto / built-in broker) · SQLite · Node-RED · ESP32 (Arduino) · UART / GPIO / I2C / SPI simulation

## 🚀 Quick Start (One-Click on Windows)

**Prerequisite:** Python 3.10+ on Windows (`python` or `py` in PATH).

```bash
git clone https://github.com/7efnawi/IOT-.git
cd IOT-
```

Then double-click **`run_all.bat`** (or run it from Command Prompt). It automatically:

- Creates a Python virtual environment (`.venv-win`) and installs `requirements.txt`
- Runs the one-shot gateway & hardware simulations (`status-app`, `week2`, `week5`)
- Starts a built-in local MQTT broker on `127.0.0.1:1883` if Mosquitto isn't already running
- Launches the live MQTT pipeline (`mqtt_monitor`, `mqtt_to_sqlite`, `secure_edge_controller`, `secure_esp32`)
- Opens the live dashboard in Chrome — Node-RED at `http://127.0.0.1:1880/dashboard/page1` if available in WSL, otherwise the built-in dashboard at `http://127.0.0.1:8080`

## 📁 Project Structure

```text
├── run_all.bat                  # One-click Windows setup & launcher
├── requirements.txt             # Python dependencies
├── status-app/
│   └── status.py                # Gateway host, OS, and timestamp check
├── week2/
│   ├── gpio_sim.py              # Mock GPIO LED (pin 17) & Button (pin 27)
│   ├── sensors_sim.py           # Simulated I2C (BME280) & SPI (MCP3008)
│   ├── esp32_uart_tx.py         # Virtual UART transmitter (/tmp/ttyESP32)
│   └── uart_receive.py          # Virtual UART receiver (/tmp/ttyPi)
├── week3/
│   ├── esp32_dht22_mqtt.ino     # Real ESP32 + DHT22 Arduino sketch
│   ├── virtual_esp32.py         # Unauthenticated virtual ESP32 MQTT publisher
│   └── mqtt_monitor.py          # MQTT subscriber & payload validator
├── week4/
│   └── mqtt_to_sqlite.py        # Logs MQTT telemetry into data/telemetry.db
├── week5/
│   ├── thermostat_logic.py      # Hysteresis logic test (ON >= 28°C, OFF < 26°C)
│   └── edge_controller.py       # Fan GPIO control + INA219 energy CSV logger
├── week6/
│   ├── secure_esp32.py          # Authenticated ESP32 publisher
│   ├── secure_edge_controller.py# Authenticated edge controller + energy logger
│   └── backup_lab.sh            # Creates tar.gz backup of data & flows
├── dashboard/
│   └── server.py                # Built-in live web dashboard (port 8080)
├── tools/
│   ├── local_mqtt_broker.py     # Zero-dependency fallback MQTT broker (port 1883)
│   └── run_all_runner.py        # Orchestrator for simulations, pipeline & browser
└── docs/                        # Node-RED flow & dashboard screenshots
```

## 📡 MQTT Topics

- **Telemetry:** `campus/lab/esp32-01/telemetry`
- **Fan actuator state:** `campus/lab/actuator/fan/state`
- **Energy telemetry:** `campus/lab/energy`

## 🔐 Lab Credentials (local simulation only)

Default credentials for the local broker, as configured in the week6 scripts — for the local lab setup only, not for any real deployment:

| Component | Client ID | Username | Password |
|---|---|---|---|
| Virtual ESP32 (`week6/secure_esp32.py`) | `esp32-01` | `esp32_node` | `EspPass123` |
| Gateway Monitor (`week3/mqtt_monitor.py`) | `pi-gateway-monitor` | `pi_gateway` | `EdgePass123` |
| SQLite Logger (`week4/mqtt_to_sqlite.py`) | `pi-sqlite-logger` | `pi_gateway` | `EdgePass123` |
| Edge Controller (`week6/secure_edge_controller.py`) | `pi-edge-controller` | `pi_gateway` | `EdgePass123` |
