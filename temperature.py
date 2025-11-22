import socket
import json
import random
import time

UDP_IP = "192.168.1.255"
UDP_PORT = 5005

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

while True:
    temp_value = round(random.uniform(50.0, 80.0), 2)
    payload = {
        "device": "temp_sensor_1",
        "temperature": temp_value,
        "unit": "C",
    }

    message = json.dumps(payload).encode()
    sock.sendto(message, (UDP_IP, UDP_PORT))
    print("Sent:", payload)

    time.sleep(3)
