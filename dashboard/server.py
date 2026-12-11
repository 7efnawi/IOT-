"""Live IoT Lab Web Dashboard serving data/telemetry.db and data/energy_log.csv."""

import csv
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "telemetry.db"
CSV_PATH = ROOT_DIR / "data" / "energy_log.csv"
HOST = "127.0.0.1"
PORT = 8080

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>IoT Lab Live Dashboard</title>
  <style>
    :root {
      --bg: #0f172a;
      --card: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --ok: #22c55e;
      --warn: #f59e0b;
    }
    * { box-sizing: border-box; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
    body { margin: 0; padding: 24px; background: var(--bg); color: var(--text); }
    header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; flex-wrap: wrap; gap: 12px; }
    h1 { margin: 0; font-size: 1.5rem; }
    .badge { padding: 6px 12px; border-radius: 999px; font-size: 0.85rem; background: #0ea5e922; color: var(--accent); border: 1px solid #38bdf844; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 24px; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; }
    .label { font-size: 0.85rem; color: var(--muted); margin-bottom: 8px; }
    .value { font-size: 1.8rem; font-weight: 700; }
    .fan-on { color: var(--ok); }
    .fan-off { color: var(--muted); }
    table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
    th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); }
    th { color: var(--muted); font-weight: 600; }
    .section-title { margin: 0 0 12px 0; font-size: 1.1rem; }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>IoT Lab Live Dashboard</h1>
      <div style="color: var(--muted); font-size: 0.9rem;">MQTT &rarr; SQLite + Edge Fan Controller + Energy Meter</div>
    </div>
    <div class="badge" id="status-badge">Connecting...</div>
  </header>

  <div class="grid">
    <div class="card">
      <div class="label">Temperature</div>
      <div class="value" id="temp">-- &deg;C</div>
    </div>
    <div class="card">
      <div class="label">Humidity</div>
      <div class="value" id="hum">-- %</div>
    </div>
    <div class="card">
      <div class="label">DC Fan (GPIO 17)</div>
      <div class="value" id="fan">--</div>
    </div>
    <div class="card">
      <div class="label">Power / Energy</div>
      <div class="value" id="power">-- W</div>
      <div style="color: var(--muted); font-size: 0.85rem; margin-top: 6px;" id="energy">Total: -- Wh</div>
    </div>
  </div>

  <div class="card">
    <h2 class="section-title">Latest Telemetry Measurements (SQLite)</h2>
    <table>
      <thead>
        <tr>
          <th>Seq</th>
          <th>Device</th>
          <th>Temp (&deg;C)</th>
          <th>Humidity (%)</th>
          <th>Received (UTC)</th>
        </tr>
      </thead>
      <tbody id="rows">
        <tr><td colspan="5" style="color: var(--muted);">Waiting for measurements...</td></tr>
      </tbody>
    </table>
  </div>

  <script>
    async function refresh() {
      try {
        const res = await fetch('/api/status');
        const data = await res.json();
        document.getElementById('status-badge').textContent = 'Live • Auto-refresh 2s';

        if (data.latest_telemetry) {
          document.getElementById('temp').textContent = data.latest_telemetry.temperature_c.toFixed(2) + ' °C';
          document.getElementById('hum').textContent = data.latest_telemetry.humidity_pct.toFixed(2) + ' %';
        }

        if (data.latest_energy) {
          const fanEl = document.getElementById('fan');
          fanEl.textContent = data.latest_energy.fan_state;
          fanEl.className = 'value ' + (data.latest_energy.fan_state === 'ON' ? 'fan-on' : 'fan-off');
          document.getElementById('power').textContent = data.latest_energy.power_W + ' W';
          document.getElementById('energy').textContent =
            'V=' + data.latest_energy.voltage_V + 'V | I=' + data.latest_energy.current_A + 'A | Total: ' + data.latest_energy.cumulative_energy_Wh + ' Wh';
        }

        const tbody = document.getElementById('rows');
        if (data.recent_measurements.length > 0) {
          tbody.innerHTML = data.recent_measurements.map(r => `
            <tr>
              <td>${r.sequence_no}</td>
              <td>${r.device_id}</td>
              <td>${Number(r.temperature_c).toFixed(2)}</td>
              <td>${Number(r.humidity_pct).toFixed(2)}</td>
              <td>${r.received_at}</td>
            </tr>
          `).join('');
        }
      } catch (e) {
        document.getElementById('status-badge').textContent = 'Disconnected';
      }
    }
    refresh();
    setInterval(refresh, 2000);
  </script>
</body>
</html>
"""


def read_dashboard_data() -> dict:
    """Read recent telemetry from SQLite and latest energy row from CSV."""
    recent_measurements = []
    if DB_PATH.exists():
        try:
            con = sqlite3.connect(DB_PATH)
            con.row_factory = sqlite3.Row
            rows = con.execute(
                "SELECT received_at, device_id, temperature_c, humidity_pct, sequence_no "
                "FROM measurements ORDER BY id DESC LIMIT 12"
            ).fetchall()
            recent_measurements = [dict(r) for r in rows]
            con.close()
        except sqlite3.Error:
            pass

    latest_energy = None
    if CSV_PATH.exists():
        try:
            with open(CSV_PATH, "r", newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
                if rows:
                    latest_energy = rows[-1]
        except OSError:
            pass

    return {
        "latest_telemetry": recent_measurements[0] if recent_measurements else None,
        "recent_measurements": recent_measurements,
        "latest_energy": latest_energy,
    }


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path.startswith("/api/status"):
            payload = json.dumps(read_dashboard_data()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        else:
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        return  # Keep terminal clean


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), DashboardHandler)
    print(f"[Dashboard] Running at http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Dashboard] Stopped.")
        server.server_close()
