import socket
import json
import time

UDP_IP = "192.168.1.255" 
UDP_PORT = 5007
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

commands = [
    {"action": "SET_LIGHT", "value": "ON"},
    {"action": "SET_BRIGHTNESS", "value": 80},
    {"action": "SET_LIGHT", "value": "OFF"}
]

for command in commands:
    sock.sendto(json.dumps(command).encode(), (UDP_IP, UDP_PORT))
    print("Command sent:", command)
    time.sleep(3)
