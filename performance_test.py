import asyncio
import subprocess
from improved_devices import TemperatureSensor, HumiditySensor

NTTTCP_PATH = r"C:\Program Files\ntttcp\ntttcp.exe"

async def run_devices_with_throughput_test():
    """Run existing devices + NTttcp measurement"""
    
    # Start your existing devices
    temp_sensor = TemperatureSensor("temp_1")
    humidity_sensor = HumiditySensor("humidity_1")
    
    # Run devices in background
    device_tasks = [
        asyncio.create_task(asyncio.to_thread(temp_sensor.run, 15)),
        asyncio.create_task(asyncio.to_thread(humidity_sensor.run, 15))
    ]
    
    await asyncio.sleep(2)
    
    # Run NTttcp test
    print("\n[TEST] Starting throughput measurement...")
    
    # Receiver
    receiver_cmd = [NTTTCP_PATH, "-r", "-m", "2,0,127.0.0.1", "-p", "5001", "-t", "10"]
    receiver_proc = subprocess.Popen(receiver_cmd, stdout=subprocess.PIPE, text=True)
    
    await asyncio.sleep(2)
    
    # Sender
    sender_cmd = [NTTTCP_PATH, "-s", "-m", "2,0,127.0.0.1", "-p", "5001", "-t", "10"]
    sender_result = subprocess.run(sender_cmd, capture_output=True, text=True)
    
    print("\n=== THROUGHPUT RESULTS ===")
    print(sender_result.stdout)
    
    receiver_output, _ = receiver_proc.communicate()
    print(receiver_output)
    
    # Stop devices
    for task in device_tasks:
        task.cancel()

if __name__ == "__main__":
    asyncio.run(run_devices_with_throughput_test())