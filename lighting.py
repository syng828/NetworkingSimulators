import socket
import json

UDP_PORT = 5007
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", UDP_PORT))

state = {"light": "OFF", "brightness": 0}

print("Lighting waiting for commands")

while True:
    data, addr = sock.recvfrom(1024)
    cmd = json.loads(data.decode())

    if cmd["action"] == "SET_LIGHT":
        state["light"] = cmd["value"]
    elif cmd["action"] == "SET_BRIGHTNESS":
        state["brightness"] = cmd["value"]

    print("New State:", state)
