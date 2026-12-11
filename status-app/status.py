from datetime import datetime
import socket
import platform

print("IoT gateway status")
print("Host:", socket.gethostname())
print("OS:", platform.platform())
print("Time:", datetime.now().isoformat(timespec="seconds"))
