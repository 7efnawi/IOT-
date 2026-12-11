import serial
from time import sleep

ser = serial.Serial('/tmp/ttyESP32', 115200, timeout=2)
seq = 1
try:
    while True:
        msg = f"ESP32_NODE,temperature=25.4,humidity=51.0,seq={seq}\n"
        ser.write(msg.encode('utf-8'))
        seq += 1
        sleep(2)
except KeyboardInterrupt:
    ser.close()
