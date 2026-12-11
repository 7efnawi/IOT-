import serial

ser = serial.Serial('/tmp/ttyPi', 115200, timeout=2)
print("Listening on virtual UART (/tmp/ttyPi) at 115200 baud... (Press Ctrl+C to stop)")
try:
    while True:
        line = ser.readline().decode(errors='replace').strip()
        if line:
            print("ESP32:", line)
except KeyboardInterrupt:
    ser.close()
