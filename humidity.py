import socket, json, random, time

UDP_IP = "192.168.1.255"  # Broadcast
UDP_PORT = 5006

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

while True:
    humidity = random.randint(30, 60)
    payload = {
        "device": "humidity_sensor_1",
        "humidity": humidity,
        "unit": "%"
    }

    sock.sendto(json.dumps(payload).encode(), (UDP_IP, UDP_PORT))
    print("Sent:", payload)
    time.sleep(3)
