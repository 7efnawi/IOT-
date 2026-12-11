#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

#define DHTPIN 4
#define DHTTYPE DHT22

const char* ssid = "WIFI_SSID";
const char* password = "WIFI_PASSWORD";
const char* mqtt_server = "192.168.1.45"; // Raspberry Pi IP
const char* topic = "campus/lab/esp32-01/telemetry";

WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);
DHT dht(DHTPIN, DHTTYPE);
unsigned long sequenceNo = 0;

void connectWiFi() {
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) delay(500);
}

void connectMQTT() {
  while (!mqtt.connected()) {
    if (mqtt.connect("esp32-01")) break;
    delay(2000);
  }
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  connectWiFi();
  mqtt.setServer(mqtt_server, 1883);
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) connectWiFi();
  if (!mqtt.connected()) connectMQTT();
  mqtt.loop();

  float t = dht.readTemperature();
  float h = dht.readHumidity();

  if (!isnan(t) && !isnan(h)) {
    char payload[180];
    snprintf(payload, sizeof(payload),
      "{\"device_id\":\"esp32-01\",\"temperature_c\":%.2f,\"humidity_pct\":%.2f,\"sequence\":%lu,\"status\":\"ok\"}",
      t, h, ++sequenceNo);
    mqtt.publish(topic, payload);
    Serial.println(payload);
    delay(5000);
  }
}
