import random
from time import sleep

def read_bme280_sim():
    temp = round(random.uniform(24.0, 27.5), 2)
    humidity = round(random.uniform(48.0, 55.0), 2)
    pressure = round(random.uniform(1010.0, 1015.0), 2)
    return temp, humidity, pressure

def read_mcp3008_sim(raw_code):
    # MCP3008 is 10-bit (0-1023)
    normalized = raw_code / 1023.0
    voltage = normalized * 3.3
    return normalized, voltage

print("--- Reading Simulated I2C (BME280) & SPI (MCP3008) ---")
for raw_adc in [0, 256, 512, 768, 1023]:
    t, h, p = read_bme280_sim()
    norm, volt = read_mcp3008_sim(raw_adc)
    print(f"BME280 -> Temp: {t} C | Hum: {h} % | Press: {p} hPa")
    print(f"MCP3008 (raw={raw_adc:4d}) -> Normalized: {norm:.3f} | Voltage: {volt:.2f} V\n")
    sleep(0.5)
