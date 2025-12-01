"""
Improved Device Simulators
These are enhanced versions of your existing code with:
- Proper timestamps
- Device discovery
- Error handling
- Realistic behavior
"""

import socket
import json
import random
import time
from datetime import datetime

# ============= Temperature Sensor (Enhanced) =============
class TemperatureSensor:
    def __init__(self, device_id="temp_sensor_1", hub_ip="192.168.1.255", hub_port=5005):
        self.device_id = device_id
        self.hub_ip = hub_ip
        self.hub_port = hub_port
        
        # Simulate realistic temperature drift
        self.base_temp = random.uniform(20.0, 24.0)
        self.temp_variance = 2.0
        
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        
        print(f"[{device_id}] Temperature sensor initialized")
        print(f"[{device_id}] Target: {hub_ip}:{hub_port}")
    
    def get_temperature(self):
        """Simulate realistic temperature with slow drift"""
        drift = random.uniform(-0.1, 0.1)
        self.base_temp += drift
        
        # Keep within bounds
        self.base_temp = max(18.0, min(28.0, self.base_temp))
        
        return round(self.base_temp, 2)
    
    def send_reading(self):
        payload = {
            "device": self.device_id,
            "device_type": "temperature_sensor",
            "temperature": self.get_temperature(),
            "unit": "C",
            "timestamp": time.time(),
            "timestamp_iso": datetime.now().isoformat(),
            "battery": random.randint(85, 100),  # Battery level
            "signal_strength": random.randint(-60, -30)  # WiFi signal in dBm
        }
        
        try:
            message = json.dumps(payload).encode()
            self.sock.sendto(message, (self.hub_ip, self.hub_port))
            print(f"[{self.device_id}] Sent: {payload['temperature']}°C")
            return True
        except Exception as e:
            print(f"[{self.device_id}] ✗ Error sending: {e}")
            return False
    
    def run(self, interval=5):
        """Continuous operation"""
        print(f"[{self.device_id}] Starting... (Ctrl+C to stop)")
        
        try:
            while True:
                self.send_reading()
                time.sleep(interval)
        except KeyboardInterrupt:
            print(f"\n[{self.device_id}] Shutting down...")

# ============= Humidity Sensor (Enhanced) =============
class HumiditySensor:
    def __init__(self, device_id="humidity_sensor_1", hub_ip="192.168.1.255", hub_port=5005):
        self.device_id = device_id
        self.hub_ip = hub_ip
        self.hub_port = hub_port
        
        self.base_humidity = random.randint(40, 55)
        
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        
        print(f"[{device_id}] Humidity sensor initialized")
    
    def get_humidity(self):
        drift = random.randint(-2, 2)
        self.base_humidity += drift
        self.base_humidity = max(30, min(70, self.base_humidity))
        return self.base_humidity
    
    def send_reading(self):
        payload = {
            "device": self.device_id,
            "device_type": "humidity_sensor",
            "humidity": self.get_humidity(),
            "unit": "%",
            "timestamp": time.time(),
            "timestamp_iso": datetime.now().isoformat(),
            "battery": random.randint(80, 100)
        }
        
        try:
            message = json.dumps(payload).encode()
            self.sock.sendto(message, (self.hub_ip, self.hub_port))
            print(f"[{self.device_id}] Sent: {payload['humidity']}%")
            return True
        except Exception as e:
            print(f"[{self.device_id}] ✗ Error: {e}")
            return False
    
    def run(self, interval=5):
        print(f"[{self.device_id}] Starting...")
        try:
            while True:
                self.send_reading()
                time.sleep(interval)
        except KeyboardInterrupt:
            print(f"\n[{self.device_id}] Shutting down...")

# ============= Smart Light (Two-Way Communication) =============
class SmartLight:
    def __init__(self, device_id="light_1", command_port=5007):
        self.device_id = device_id
        self.command_port = command_port
        
        # State
        self.state = "OFF"
        self.brightness = 0
        
        # Socket for receiving commands
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", command_port))
        
        print(f"[{device_id}] Smart light initialized")
        print(f"[{device_id}] Listening on port {command_port}")
    
    def process_command(self, command):
        """Handle commands from hub/cloud"""
        action = command.get("action")
        
        if action == "SET_LIGHT":
            self.state = command.get("value", "OFF")
            print(f"[{self.device_id}] 💡 Light turned {self.state}")
        
        elif action == "SET_BRIGHTNESS":
            self.brightness = command.get("value", 0)
            print(f"[{self.device_id}] 🔆 Brightness set to {self.brightness}%")
        
        elif action == "TOGGLE":
            self.state = "OFF" if self.state == "ON" else "ON"
            print(f"[{self.device_id}] 🔄 Toggled to {self.state}")
        
        # Log state
        print(f"[{self.device_id}] Current state: {self.state}, Brightness: {self.brightness}%")
    
    def run(self):
        """Listen for commands"""
        print(f"[{self.device_id}] Waiting for commands...")
        
        try:
            while True:
                data, addr = self.sock.recvfrom(1024)
                
                try:
                    command = json.loads(data.decode())
                    
                    # Check if command is for this device
                    if command.get("target") == self.device_id or not command.get("target"):
                        print(f"[{self.device_id}] ← Command from {addr}: {command}")
                        self.process_command(command)
                    
                except json.JSONDecodeError:
                    print(f"[{self.device_id}] ✗ Invalid JSON from {addr}")
                
        except KeyboardInterrupt:
            print(f"\n[{self.device_id}] Shutting down...")

# ============= Motion Sensor =============
class MotionSensor:
    def __init__(self, device_id="motion_sensor_1", hub_ip="192.168.1.255", hub_port=5005):
        self.device_id = device_id
        self.hub_ip = hub_ip
        self.hub_port = hub_port
        
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        
        print(f"[{device_id}] Motion sensor initialized")
    
    def detect_motion(self):
        """Simulate motion detection (70% no motion, 30% motion detected)"""
        return random.random() < 0.3
    
    def send_reading(self):
        motion_detected = self.detect_motion()
        
        payload = {
            "device": self.device_id,
            "device_type": "motion_sensor",
            "motion_detected": motion_detected,
            "timestamp": time.time(),
            "timestamp_iso": datetime.now().isoformat()
        }
        
        message = json.dumps(payload).encode()
        self.sock.sendto(message, (self.hub_ip, self.hub_port))
        
        icon = "🚶" if motion_detected else "🔇"
        print(f"[{self.device_id}] {icon} Motion: {motion_detected}")
    
    def run(self, interval=3):
        print(f"[{self.device_id}] Starting...")
        try:
            while True:
                self.send_reading()
                time.sleep(interval)
        except KeyboardInterrupt:
            print(f"\n[{self.device_id}] Shutting down...")

# ============= Run Individual Devices =============
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python improved_devices.py [temp|humidity|light|motion]")
        sys.exit(1)
    
    device_type = sys.argv[1].lower()
    
    if device_type == "temp":
        sensor = TemperatureSensor()
        sensor.run()
    
    elif device_type == "humidity":
        sensor = HumiditySensor()
        sensor.run()
    
    elif device_type == "light":
        light = SmartLight()
        light.run()
    
    elif device_type == "motion":
        sensor = MotionSensor()
        sensor.run()
    
    else:
        print(f"Unknown device type: {device_type}")
        print("Available: temp, humidity, light, motion")