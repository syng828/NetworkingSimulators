"""
Smart Home Hub - Simulates Alexa's Local Gateway
Routes messages between devices, cloud, and control commands
"""
import socket
import json
import threading
import time
from datetime import datetime
from collections import defaultdict

class SmartHomeHub:
    def __init__(self):
        # Network configuration
        self.device_listener_port = 5005  # Listen for device updates
        self.command_port = 5007          # Send commands to devices
        self.cloud_port = 8080            # Forward to cloud API
        
        # Device registry
        self.devices = {}
        self.device_last_seen = {}
        self.device_states = defaultdict(dict)
        
        # Sockets
        self.device_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.device_sock.bind(("0.0.0.0", self.device_listener_port))
        self.device_sock.settimeout(1.0)
        
        self.command_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.command_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        
        print(f"[HUB] Smart Home Hub Started")
        print(f"[HUB] Listening for devices on port {self.device_listener_port}")
        print(f"[HUB] Command port: {self.command_port}")
        
    def validate_device_message(self, data):
        """Validate incoming device messages"""
        required_fields = ["device", "timestamp"]
        
        if not all(field in data for field in required_fields):
            return False, "Missing required fields"
        
        # Check device ID format
        if not isinstance(data["device"], str) or len(data["device"]) < 5:
            return False, "Invalid device ID"
        
        return True, "Valid"
    
    def register_device(self, device_id, device_type):
        """Register or update device in registry"""
        if device_id not in self.devices:
            self.devices[device_id] = {
                "type": device_type,
                "registered": datetime.now().isoformat(),
                "status": "online"
            }
            print(f"[HUB] ✓ New device registered: {device_id} ({device_type})")
        
        self.device_last_seen[device_id] = time.time()
    
    def check_device_health(self):
        """Detect offline devices (haven't sent data in 15 seconds)"""
        while True:
            current_time = time.time()
            for device_id, last_seen in list(self.device_last_seen.items()):
                if current_time - last_seen > 15:
                    if self.devices[device_id]["status"] == "online":
                        self.devices[device_id]["status"] = "offline"
                        print(f"[HUB] ⚠ Device offline: {device_id}")
            
            time.sleep(5)
    
    def forward_to_cloud(self, data):
        """Simulate forwarding to AWS IoT Core / Alexa Cloud"""
        cloud_payload = {
            "hub_id": "hub_001",
            "timestamp": datetime.now().isoformat(),
            "device_data": data,
            "destination": "aws_iot_core"
        }
        
        # In real system, this would be HTTPS POST or MQTT publish
        print(f"[HUB→CLOUD] Forwarding to cloud: {data['device']}")
        # You can implement actual HTTP POST here using requests library
    
    def send_command_to_device(self, device_id, action, value):
        """Send control command to specific device"""
        command = {
            "target": device_id,
            "action": action,
            "value": value,
            "timestamp": time.time(),
            "source": "hub"
        }
        
        message = json.dumps(command).encode()
        self.command_sock.sendto(message, ("192.168.1.255", self.command_port))
        print(f"[HUB→DEVICE] Command sent: {action} → {device_id}")
    
    def process_automation_rules(self, device_id, data):
        """Smart home automation logic"""
        # Example: If temperature too low, suggest heating
        if "temperature" in data:
            temp = data["temperature"]
            if temp < 18:
                print(f"[HUB] 🔥 Low temp detected ({temp}°C) - Heating recommended")
                # self.send_command_to_device("heater_1", "TURN_ON", True)
        
        # Example: If humidity too high, suggest dehumidifier
        if "humidity" in data:
            humidity = data["humidity"]
            if humidity > 65:
                print(f"[HUB] 💧 High humidity ({humidity}%) - Dehumidifier recommended")
        
        # Example: Low light → turn on lights
        if "light_level" in data:
            if data["light_level"] < 20:
                print(f"[HUB] 💡 Low light detected - Turning on lights")
                self.send_command_to_device("light_1", "SET_LIGHT", "ON")
    
    def listen_for_devices(self):
        """Main loop: receive device messages"""
        print("[HUB] Listening for device messages...")
        
        while True:
            try:
                data, addr = self.device_sock.recvfrom(4096)
                
                try:
                    message = json.loads(data.decode())
                    
                    # Validate message
                    is_valid, error = self.validate_device_message(message)
                    if not is_valid:
                        print(f"[HUB] ✗ Invalid message from {addr}: {error}")
                        continue
                    
                    device_id = message["device"]
                    
                    # Determine device type
                    device_type = "unknown"
                    if "temperature" in message:
                        device_type = "temperature_sensor"
                    elif "humidity" in message:
                        device_type = "humidity_sensor"
                    elif "light_level" in message:
                        device_type = "light_sensor"
                    elif "motion" in message:
                        device_type = "motion_sensor"
                    
                    # Register device
                    self.register_device(device_id, device_type)
                    
                    # Update device state
                    self.device_states[device_id].update(message)
                    
                    # Log receipt
                    print(f"[HUB←DEVICE] {device_id}: {message}")
                    
                    # Forward to cloud
                    self.forward_to_cloud(message)
                    
                    # Run automation rules
                    self.process_automation_rules(device_id, message)
                    
                except json.JSONDecodeError:
                    print(f"[HUB] ✗ Malformed JSON from {addr}")
                    
            except socket.timeout:
                continue
            except Exception as e:
                print(f"[HUB] Error: {e}")
    
    def run(self):
        """Start hub with all threads"""
        # Thread 1: Listen for device messages
        device_thread = threading.Thread(target=self.listen_for_devices, daemon=True)
        device_thread.start()
        
        # Thread 2: Monitor device health
        health_thread = threading.Thread(target=self.check_device_health, daemon=True)
        health_thread.start()
        
        # Keep main thread alive and show status
        try:
            while True:
                time.sleep(10)
                print(f"\n[HUB] Status: {len(self.devices)} devices registered")
                for dev_id, info in self.devices.items():
                    status_icon = "🟢" if info["status"] == "online" else "🔴"
                    print(f"  {status_icon} {dev_id} ({info['type']}) - {info['status']}")
                print()
        except KeyboardInterrupt:
            print("\n[HUB] Shutting down...")

if __name__ == "__main__":
    hub = SmartHomeHub()
    hub.run()