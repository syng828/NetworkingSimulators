"""
MQTT Multi-Sensor Device
Simulates realistic Alexa-compatible smart sensor
Uses MQTT protocol (industry standard for IoT)

Install: pip install paho-mqtt
"""
import json
import time
import random
from datetime import datetime
import paho.mqtt.client as mqtt

class SmartSensor:
    def __init__(self, device_id, sensor_types):
        self.device_id = device_id
        self.sensor_types = sensor_types  # ['temperature', 'humidity', 'motion', etc.]
        
        # MQTT Configuration (simulates AWS IoT Core / Alexa backend)
        self.mqtt_broker = "localhost"  # Use "test.mosquitto.org" for real testing
        self.mqtt_port = 1883
        self.topic_prefix = f"alexa/devices/{device_id}"
        
        # Device state
        self.is_connected = False
        self.command_received = None
        
        # Initialize MQTT client
        self.client = mqtt.Client(client_id=device_id)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        
        print(f"[{device_id}] Initializing smart sensor")
        print(f"[{device_id}] Sensor types: {sensor_types}")
    
    def on_connect(self, client, userdata, flags, rc):
        """Called when device connects to MQTT broker"""
        if rc == 0:
            self.is_connected = True
            print(f"[{self.device_id}] ✓ Connected to MQTT broker")
            
            # Subscribe to command topic (for Alexa voice commands)
            command_topic = f"{self.topic_prefix}/commands"
            self.client.subscribe(command_topic)
            print(f"[{self.device_id}] Subscribed to: {command_topic}")
            
            # Publish device registration
            self.register_device()
        else:
            print(f"[{self.device_id}] ✗ Connection failed: {rc}")
    
    def on_message(self, client, userdata, msg):
        """Handle commands from Alexa/Cloud"""
        try:
            command = json.loads(msg.payload.decode())
            print(f"[{self.device_id}] ← Command received: {command}")
            
            # Process commands (e.g., "Alexa, turn off the temperature sensor")
            if command.get("action") == "DISABLE":
                print(f"[{self.device_id}] Sensor disabled by user")
            elif command.get("action") == "REQUEST_STATUS":
                self.publish_status()
                
        except Exception as e:
            print(f"[{self.device_id}] Error processing command: {e}")
    
    def register_device(self):
        """Send device registration to cloud (like Alexa device discovery)"""
        registration = {
            "device_id": self.device_id,
            "device_type": "multi_sensor",
            "capabilities": self.sensor_types,
            "manufacturer": "SmartHome Inc",
            "model": "SH-2000",
            "firmware": "v2.1.0",
            "registered_at": datetime.now().isoformat()
        }
        
        topic = f"{self.topic_prefix}/register"
        self.client.publish(topic, json.dumps(registration), qos=1)
        print(f"[{self.device_id}] Device registered with cloud")
    
    def generate_sensor_data(self):
        """Generate realistic sensor readings"""
        data = {
            "device_id": self.device_id,
            "timestamp": datetime.now().isoformat(),
        }
        
        # Generate readings based on sensor type
        if "temperature" in self.sensor_types:
            data["temperature"] = round(random.uniform(18.0, 28.0), 2)
            data["temperature_unit"] = "C"
        
        if "humidity" in self.sensor_types:
            data["humidity"] = random.randint(35, 65)
            data["humidity_unit"] = "%"
        
        if "motion" in self.sensor_types:
            data["motion_detected"] = random.choice([True, False])
        
        if "light" in self.sensor_types:
            data["light_level"] = random.randint(0, 100)
            data["light_unit"] = "lux"
        
        if "door" in self.sensor_types:
            data["door_state"] = random.choice(["open", "closed"])
        
        if "air_quality" in self.sensor_types:
            data["pm25"] = random.randint(5, 50)
            data["co2"] = random.randint(400, 1000)
        
        return data
    
    def publish_sensor_data(self, data):
        """Publish sensor readings to MQTT broker (cloud)"""
        topic = f"{self.topic_prefix}/telemetry"
        
        payload = json.dumps(data)
        result = self.client.publish(topic, payload, qos=1)
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"[{self.device_id}] → Published: {data}")
        else:
            print(f"[{self.device_id}] ✗ Publish failed")
    
    def publish_status(self):
        """Publish device health/status (battery, signal strength, etc.)"""
        status = {
            "device_id": self.device_id,
            "online": True,
            "battery_level": random.randint(60, 100),
            "signal_strength": random.randint(-70, -30),  # dBm
            "uptime_seconds": int(time.time()),
            "timestamp": datetime.now().isoformat()
        }
        
        topic = f"{self.topic_prefix}/status"
        self.client.publish(topic, json.dumps(status), qos=1)
        print(f"[{self.device_id}] Status update sent")
    
    def connect_and_run(self):
        """Connect to MQTT broker and start sending data"""
        try:
            print(f"[{self.device_id}] Connecting to MQTT broker at {self.mqtt_broker}:{self.mqtt_port}")
            self.client.connect(self.mqtt_broker, self.mqtt_port, 60)
            self.client.loop_start()  # Start background thread for MQTT
            
            # Wait for connection
            timeout = 10
            while not self.is_connected and timeout > 0:
                time.sleep(1)
                timeout -= 1
            
            if not self.is_connected:
                print(f"[{self.device_id}] Failed to connect to MQTT broker")
                return
            
            # Main sensor loop
            print(f"[{self.device_id}] Starting sensor readings...")
            reading_count = 0
            
            while True:
                # Generate and publish sensor data
                sensor_data = self.generate_sensor_data()
                self.publish_sensor_data(sensor_data)
                
                # Periodically publish status
                reading_count += 1
                if reading_count % 10 == 0:  # Every 10 readings
                    self.publish_status()
                
                time.sleep(5)  # Read every 5 seconds
                
        except KeyboardInterrupt:
            print(f"\n[{self.device_id}] Shutting down...")
            self.client.loop_stop()
            self.client.disconnect()
        except Exception as e:
            print(f"[{self.device_id}] Error: {e}")

# Example usage
if __name__ == "__main__":
    # Create different sensor types
    import sys
    
    if len(sys.argv) > 1:
        sensor_type = sys.argv[1]
    else:
        sensor_type = "living_room"
    
    # Define sensor configurations
    sensor_configs = {
        "living_room": {
            "id": "sensor_living_room_001",
            "types": ["temperature", "humidity", "light", "motion"]
        },
        "bedroom": {
            "id": "sensor_bedroom_001", 
            "types": ["temperature", "humidity"]
        },
        "front_door": {
            "id": "sensor_front_door_001",
            "types": ["door", "motion"]
        },
        "kitchen": {
            "id": "sensor_kitchen_001",
            "types": ["temperature", "humidity", "air_quality"]
        }
    }
    
    config = sensor_configs.get(sensor_type, sensor_configs["living_room"])
    
    sensor = SmartSensor(
        device_id=config["id"],
        sensor_types=config["types"]
    )
    
    sensor.connect_and_run()