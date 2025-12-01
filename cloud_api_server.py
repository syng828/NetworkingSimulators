"""
Cloud API Server - Simulates AWS IoT Core / Alexa Backend
Receives data from hub, stores it, provides REST API
Acts as the cloud component in the architecture

Install: pip install fastapi uvicorn paho-mqtt
Run: python cloud_api_server.py
API will be at: http://localhost:8000
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime
import paho.mqtt.client as mqtt
import json
import threading
import uvicorn

# FastAPI app
app = FastAPI(title="Smart Home Cloud API", version="1.0.0")

# In-memory database (simulates DynamoDB / cloud database)
device_registry = {}
telemetry_data = []  # Stores last 100 readings
device_commands = {}

# MQTT Client for receiving data from devices
mqtt_client = None

class DeviceRegistration(BaseModel):
    device_id: str
    device_type: str
    capabilities: List[str]
    manufacturer: Optional[str] = "Unknown"
    model: Optional[str] = "Unknown"

class TelemetryReading(BaseModel):
    device_id: str
    timestamp: str
    data: Dict

class DeviceCommand(BaseModel):
    device_id: str
    action: str
    parameters: Optional[Dict] = {}

# ============= MQTT Handler (receives from devices) =============
def on_mqtt_connect(client, userdata, flags, rc):
    if rc == 0:
        print("[CLOUD] ✓ Connected to MQTT broker")
        # Subscribe to all device topics
        client.subscribe("alexa/devices/+/telemetry")
        client.subscribe("alexa/devices/+/register")
        client.subscribe("alexa/devices/+/status")
        print("[CLOUD] Subscribed to device topics")
    else:
        print(f"[CLOUD] ✗ MQTT connection failed: {rc}")

def on_mqtt_message(client, userdata, msg):
    """Process incoming messages from devices"""
    try:
        payload = json.loads(msg.payload.decode())
        topic_parts = msg.topic.split('/')
        
        if len(topic_parts) >= 3:
            device_id = topic_parts[2]
            message_type = topic_parts[-1]
            
            if message_type == "register":
                # Device registration
                device_registry[device_id] = {
                    **payload,
                    "registered_at": datetime.now().isoformat(),
                    "last_seen": datetime.now().isoformat(),
                    "status": "online"
                }
                print(f"[CLOUD] Device registered: {device_id}")
            
            elif message_type == "telemetry":
                # Store telemetry data
                telemetry_entry = {
                    "device_id": device_id,
                    "timestamp": payload.get("timestamp", datetime.now().isoformat()),
                    "data": payload
                }
                telemetry_data.append(telemetry_entry)
                
                # Keep only last 100 readings
                if len(telemetry_data) > 100:
                    telemetry_data.pop(0)
                
                # Update device last seen
                if device_id in device_registry:
                    device_registry[device_id]["last_seen"] = datetime.now().isoformat()
                
                print(f"[CLOUD] Telemetry from {device_id}: {payload}")
            
            elif message_type == "status":
                # Device status update
                if device_id in device_registry:
                    device_registry[device_id]["health"] = payload
                print(f"[CLOUD] Status from {device_id}: {payload}")
    
    except Exception as e:
        print(f"[CLOUD] Error processing MQTT message: {e}")

def start_mqtt_listener():
    """Start MQTT client in background thread"""
    global mqtt_client
    
    mqtt_client = mqtt.Client(client_id="cloud_server")
    mqtt_client.on_connect = on_mqtt_connect
    mqtt_client.on_message = on_mqtt_message
    
    try:
        mqtt_client.connect("localhost", 1883, 60)
        mqtt_client.loop_start()
        print("[CLOUD] MQTT listener started")
    except Exception as e:
        print(f"[CLOUD] Failed to start MQTT: {e}")

# ============= REST API Endpoints =============

@app.get("/")
def root():
    """API health check"""
    return {
        "service": "Smart Home Cloud API",
        "status": "online",
        "timestamp": datetime.now().isoformat(),
        "registered_devices": len(device_registry),
        "total_readings": len(telemetry_data)
    }

@app.get("/devices")
def list_devices():
    """List all registered devices"""
    return {
        "count": len(device_registry),
        "devices": device_registry
    }

@app.get("/devices/{device_id}")
def get_device(device_id: str):
    """Get specific device details"""
    if device_id not in device_registry:
        raise HTTPException(status_code=404, detail="Device not found")
    
    return device_registry[device_id]

@app.post("/devices/register")
def register_device(device: DeviceRegistration):
    """Register a new device (REST alternative to MQTT)"""
    device_registry[device.device_id] = {
        **device.dict(),
        "registered_at": datetime.now().isoformat(),
        "status": "online"
    }
    
    return {
        "message": "Device registered successfully",
        "device_id": device.device_id
    }

@app.get("/telemetry")
def get_all_telemetry(limit: int = 20):
    """Get recent telemetry data from all devices"""
    return {
        "count": len(telemetry_data),
        "readings": telemetry_data[-limit:]
    }

@app.get("/telemetry/{device_id}")
def get_device_telemetry(device_id: str, limit: int = 10):
    """Get telemetry data for specific device"""
    device_readings = [
        reading for reading in telemetry_data 
        if reading["device_id"] == device_id
    ]
    
    return {
        "device_id": device_id,
        "count": len(device_readings),
        "readings": device_readings[-limit:]
    }

@app.post("/commands/{device_id}")
def send_command(device_id: str, command: DeviceCommand):
    """Send command to device (e.g., from Alexa voice command)"""
    if device_id not in device_registry:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Publish command via MQTT
    command_topic = f"alexa/devices/{device_id}/commands"
    command_payload = {
        "action": command.action,
        "parameters": command.parameters,
        "timestamp": datetime.now().isoformat(),
        "source": "cloud_api"
    }
    
    if mqtt_client:
        mqtt_client.publish(command_topic, json.dumps(command_payload))
    
    # Log command
    if device_id not in device_commands:
        device_commands[device_id] = []
    
    device_commands[device_id].append({
        "command": command.dict(),
        "sent_at": datetime.now().isoformat()
    })
    
    return {
        "message": "Command sent",
        "device_id": device_id,
        "command": command.dict()
    }

@app.get("/analytics/summary")
def get_analytics():
    """Analytics dashboard data"""
    # Calculate averages
    temp_readings = [r["data"].get("temperature") for r in telemetry_data if "temperature" in r["data"]]
    humidity_readings = [r["data"].get("humidity") for r in telemetry_data if "humidity" in r["data"]]
    
    return {
        "total_devices": len(device_registry),
        "online_devices": sum(1 for d in device_registry.values() if d.get("status") == "online"),
        "total_readings": len(telemetry_data),
        "average_temperature": round(sum(temp_readings) / len(temp_readings), 2) if temp_readings else None,
        "average_humidity": round(sum(humidity_readings) / len(humidity_readings), 2) if humidity_readings else None,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
def health_check():
    """System health check"""
    return {
        "status": "healthy",
        "mqtt_connected": mqtt_client is not None and mqtt_client.is_connected(),
        "uptime": "running",
        "timestamp": datetime.now().isoformat()
    }

# ============= Startup =============

@app.on_event("startup")
def startup_event():
    """Initialize MQTT listener when API starts"""
    mqtt_thread = threading.Thread(target=start_mqtt_listener, daemon=True)
    mqtt_thread.start()
    print("[CLOUD] Cloud API Server started")
    print("[CLOUD] Access API at: http://localhost:8000")
    print("[CLOUD] Docs at: http://localhost:8000/docs")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)