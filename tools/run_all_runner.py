"""Cross-platform orchestrator invoked by run_all.bat.

Runs one-shot simulations, starts the local MQTT broker (if port 1883 is free),
launches the live MQTT pipeline + Web Dashboard, opens the browser, and cleans
up all child processes on Ctrl+C.
"""

import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PYTHON = sys.executable


def open_in_browser(urls: list[str]) -> None:
    """Open URLs in Google Chrome if available, otherwise the default browser."""
    chrome_candidates = [
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    chrome_exe = next((p for p in chrome_candidates if p and Path(p).exists()), None)
    if chrome_exe:
        subprocess.Popen([chrome_exe, *urls])
    else:
        for url in urls:
            webbrowser.open(url)


def is_port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def run_oneshot(rel_path: str, title: str) -> None:
    print(f"\n--- {title} ---")
    subprocess.run([PYTHON, str(ROOT_DIR / rel_path)], check=True)


def main() -> None:
    print("==========================================")
    print("  IoT Lab - Full Project Runner")
    print("==========================================")

    # 1. One-shot checks & simulations
    run_oneshot("status-app/status.py", "[1/4] Gateway Status (status-app)")
    run_oneshot("week2/gpio_sim.py", "[2/4] Week 2: GPIO Simulation")
    run_oneshot("week2/sensors_sim.py", "[3/4] Week 2: Sensors Simulation")
    run_oneshot("week5/thermostat_logic.py", "[4/4] Week 5: Thermostat Logic")

    procs: list[subprocess.Popen] = []
    try:
        print("\n--- Starting Live Services ---")

        # 2. Start local MQTT broker if nothing is listening on 1883
        if not is_port_open("127.0.0.1", 1883):
            procs.append(subprocess.Popen([PYTHON, "-u", str(ROOT_DIR / "tools/local_mqtt_broker.py")]))
            for _ in range(20):
                if is_port_open("127.0.0.1", 1883):
                    break
                time.sleep(0.2)
        else:
            print("[Broker] Using existing MQTT broker on 127.0.0.1:1883")

        # 3. Start MQTT pipeline (Week 3 Monitor, Week 4 SQLite, Week 6 Secure Edge + ESP32)
        for script in [
            "week3/mqtt_monitor.py",
            "week4/mqtt_to_sqlite.py",
            "week6/secure_edge_controller.py",
        ]:
            procs.append(subprocess.Popen([PYTHON, "-u", str(ROOT_DIR / script)]))

        time.sleep(0.8)
        procs.append(subprocess.Popen([PYTHON, "-u", str(ROOT_DIR / "week6/secure_esp32.py")]))

        # 4. Start Node-RED in WSL if available and port 1880 is not already listening
        if not is_port_open("127.0.0.1", 1880) and shutil.which("wsl"):
            try:
                has_nr = subprocess.run(
                    ["wsl", "-e", "bash", "-lc", "command -v node-red >/dev/null 2>&1"],
                    timeout=5,
                ).returncode == 0
                if has_nr:
                    print("[Node-RED] Starting Node-RED via WSL on http://127.0.0.1:1880 ...")
                    procs.append(subprocess.Popen(["wsl", "-e", "bash", "-lc", "node-red"]))
                    for _ in range(30):
                        if is_port_open("127.0.0.1", 1880):
                            break
                        time.sleep(0.5)
            except Exception:
                pass
        elif is_port_open("127.0.0.1", 1880):
            print("[Node-RED] Already running on 127.0.0.1:1880")

        # 5. Start built-in fallback dashboard on 8080 if free
        if not is_port_open("127.0.0.1", 8080):
            procs.append(subprocess.Popen([PYTHON, "-u", str(ROOT_DIR / "dashboard/server.py")]))
            for _ in range(20):
                if is_port_open("127.0.0.1", 8080):
                    break
                time.sleep(0.2)

        if is_port_open("127.0.0.1", 1880):
            dashboard_url = "http://127.0.0.1:1880/dashboard/page1"
            flow_url = "http://127.0.0.1:1880/"
            print("\n==========================================")
            print(f"  Node-RED Flow:      {flow_url}")
            print(f"  Node-RED Dashboard: {dashboard_url}")
            print("  Press Ctrl+C to stop all services.")
            print("==========================================\n")
            open_in_browser([dashboard_url, flow_url])
        else:
            fallback_url = "http://127.0.0.1:8080"
            print("\n==========================================")
            print(f"  Live Dashboard: {fallback_url}")
            print("  Press Ctrl+C to stop all services.")
            print("==========================================\n")
            open_in_browser([fallback_url])

        while True:
            for p in procs:
                if p.poll() is not None:
                    raise RuntimeError(f"Service exited unexpectedly with code {p.returncode}")
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n[Runner] Stopping all services...")
    finally:
        for p in reversed(procs):
            if p.poll() is None:
                p.terminate()
        for p in procs:
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()
        print("[Runner] All services stopped.")


if __name__ == "__main__":
    main()
