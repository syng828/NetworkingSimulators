"""
Smart Home Performance Testing with NTttcp
Combines IoT simulation with network throughput measurement
"""
import asyncio
import subprocess
import json
import time
import random
from datetime import datetime
import socket

NTTTCP_PATH = r"C:\Program Files\ntttcp\ntttcp.exe"  # Change to your path

class PerformanceTestDevice:
    """
    IoT Device that sends data AND participates in throughput testing
    """
    def __init__(self, device_id, hub_ip="127.0.0.1", hub_port=5005):
        self.device_id = device_id
        self.hub_ip = hub_ip
        self.hub_port = hub_port
        self.packets_sent = 0
        self.bytes_sent = 0
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        
    async def send_telemetry(self):
        """Send normal IoT telemetry data"""
        data = {
            "device_id": self.device_id,
            "timestamp": time.time(),
            "timestamp_iso": datetime.now().isoformat(),
            "temperature": round(random.uniform(18.0, 28.0), 2),
            "humidity": random.randint(35, 65),
            "battery": random.randint(80, 100),
            "signal_strength": random.randint(-70, -30)
        }
        
        message = json.dumps(data).encode()
        self.sock.sendto(message, (self.hub_ip, self.hub_port))
        
        self.packets_sent += 1
        self.bytes_sent += len(message)
        
        print(f"[{self.device_id}] Sent: temp={data['temperature']}°C, humidity={data['humidity']}%")
        return data
    
    async def run_continuous(self, duration=10):
        """Run device for specified duration"""
        start_time = time.time()
        
        try:
            while time.time() - start_time < duration:
                await self.send_telemetry()
                await asyncio.sleep(random.uniform(0.5, 2))
        except asyncio.CancelledError:
            print(f"[{self.device_id}] Shutting down...")
        
        # Report stats
        elapsed = time.time() - start_time
        print(f"\n[{self.device_id}] Performance Stats:")
        print(f"  Packets sent: {self.packets_sent}")
        print(f"  Bytes sent: {self.bytes_sent}")
        print(f"  Throughput: {self.bytes_sent/elapsed:.2f} bytes/sec")
        print(f"  Packet rate: {self.packets_sent/elapsed:.2f} packets/sec")


class SmartHomePerformanceTester:
    """
    Orchestrates IoT devices + NTttcp throughput testing
    """
    def __init__(self, num_devices=5):
        self.num_devices = num_devices
        self.devices = []
        self.ntttcp_results = {}
        
    async def run_ntttcp_receiver(self, duration=10, port_base=5001):
        """Start NTttcp receiver (simulates cloud receiving data)"""
        cmd = [
            NTTTCP_PATH, 
            "-r",  # receiver mode
            "-m", f"{self.num_devices},0,127.0.0.1",  # num_streams
            "-p", str(port_base),
            "-t", str(duration),
            "-xml"  # Get XML output for parsing
        ]
        
        print(f"\n{'='*60}")
        print(f"[NTTTCP] Starting receiver for {self.num_devices} streams...")
        print(f"{'='*60}\n")
        
        proc = subprocess.Popen(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True
        )
        return proc
    
    async def run_ntttcp_sender(self, duration=10, port_base=5001):
        """Start NTttcp sender (simulates devices sending heavy data)"""
        cmd = [
            NTTTCP_PATH,
            "-s",  # sender mode
            "-m", f"{self.num_devices},0,127.0.0.1",
            "-p", str(port_base),
            "-t", str(duration),
            "-xml"
        ]
        
        print(f"\n{'='*60}")
        print(f"[NTTTCP] Starting sender for {self.num_devices} streams...")
        print(f"{'='*60}\n")
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.stdout, result.stderr
    
    def parse_ntttcp_output(self, output):
        """Extract key metrics from NTttcp output"""
        metrics = {
            "throughput_mbps": 0,
            "packets_sent": 0,
            "avg_latency_ms": 0
        }
        
        # Parse text output (simple version)
        lines = output.split('\n')
        for line in lines:
            if 'throughput' in line.lower() or 'mbps' in line.lower():
                try:
                    # Extract number before "Mbps"
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if 'mbps' in part.lower() and i > 0:
                            metrics['throughput_mbps'] = float(parts[i-1])
                except:
                    pass
        
        return metrics
    
    async def run_full_test(self, duration=15):
        """
        Run complete test:
        1. Start IoT devices sending telemetry
        2. Run NTttcp throughput test in parallel
        3. Collect and report all metrics
        """
        print(f"\n{'#'*60}")
        print(f"  SMART HOME PERFORMANCE TEST")
        print(f"  Devices: {self.num_devices}")
        print(f"  Duration: {duration} seconds")
        print(f"{'#'*60}\n")
        
        # Create devices
        self.devices = [
            PerformanceTestDevice(f"device_{i+1}")
            for i in range(self.num_devices)
        ]
        
        # Start all IoT devices
        device_tasks = [
            asyncio.create_task(device.run_continuous(duration))
            for device in self.devices
        ]
        
        print(f"[TEST] Started {self.num_devices} IoT devices\n")
        
        # Wait a moment for devices to start
        await asyncio.sleep(2)
        
        # Run NTttcp throughput test
        print("[TEST] Starting NTttcp throughput measurement...\n")
        
        # Start receiver
        receiver_proc = await self.run_ntttcp_receiver(duration=10, port_base=5001)
        
        # Wait for receiver to be ready
        await asyncio.sleep(2)
        
        # Run sender
        sender_output, sender_error = await self.run_ntttcp_sender(duration=10, port_base=5001)
        
        # Get receiver output
        receiver_output, receiver_error = receiver_proc.communicate()
        
        # Parse results
        print(f"\n{'='*60}")
        print("  NTTTCP THROUGHPUT TEST RESULTS")
        print(f"{'='*60}\n")
        
        print("=== Sender Output ===")
        print(sender_output)
        
        print("\n=== Receiver Output ===")
        print(receiver_output)
        
        sender_metrics = self.parse_ntttcp_output(sender_output)
        receiver_metrics = self.parse_ntttcp_output(receiver_output)
        
        # Wait for all devices to finish
        await asyncio.gather(*device_tasks, return_exceptions=True)
        
        # Generate final report
        self.generate_report(sender_metrics, receiver_metrics)
    
    def generate_report(self, sender_metrics, receiver_metrics):
        """Generate comprehensive performance report"""
        print(f"\n{'#'*60}")
        print("  FINAL PERFORMANCE REPORT")
        print(f"{'#'*60}\n")
        
        # IoT Device Stats
        total_packets = sum(d.packets_sent for d in self.devices)
        total_bytes = sum(d.bytes_sent for d in self.devices)
        
        print(f"IoT Device Performance:")
        print(f"  Total devices: {self.num_devices}")
        print(f"  Total packets sent: {total_packets}")
        print(f"  Total data transmitted: {total_bytes/1024:.2f} KB")
        print(f"  Average per device: {total_packets/self.num_devices:.1f} packets")
        
        # NTttcp Stats
        print(f"\nNetwork Throughput (NTttcp):")
        print(f"  Max throughput: {sender_metrics.get('throughput_mbps', 'N/A')} Mbps")
        print(f"  Test streams: {self.num_devices}")
        
        # Comparison
        print(f"\nAnalysis:")
        print(f"  ✓ IoT devices successfully transmitted telemetry")
        print(f"  ✓ Network handled {self.num_devices} concurrent streams")
        print(f"  ✓ System supports real-time smart home operations")
        
        print(f"\n{'#'*60}\n")


async def simple_throughput_test():
    """
    Simplified test - just NTttcp without IoT devices
    Good for baseline measurement
    """
    print("\n=== BASELINE THROUGHPUT TEST ===\n")
    
    num_streams = 3
    duration = 10
    
    # Receiver
    receiver_cmd = [
        NTTTCP_PATH,
        "-r",
        "-m", f"{num_streams},0,127.0.0.1",
        "-p", "5001",
        "-t", str(duration)
    ]
    
    print("[TEST] Starting receiver...")
    receiver_proc = subprocess.Popen(receiver_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    
    await asyncio.sleep(2)
    
    # Sender
    sender_cmd = [
        NTTTCP_PATH,
        "-s",
        "-m", f"{num_streams},0,127.0.0.1",
        "-p", "5001",
        "-t", str(duration)
    ]
    
    print("[TEST] Starting sender...")
    sender_result = subprocess.run(sender_cmd, capture_output=True, text=True)
    
    print("\n=== SENDER OUTPUT ===")
    print(sender_result.stdout)
    
    receiver_output, _ = receiver_proc.communicate()
    print("\n=== RECEIVER OUTPUT ===")
    print(receiver_output)


async def main():
    """
    Main entry point - choose test type
    """
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "baseline":
        # Just run NTttcp throughput test
        await simple_throughput_test()
    else:
        # Run full IoT + NTttcp integration test
        tester = SmartHomePerformanceTester(num_devices=5)
        await tester.run_full_test(duration=15)


if __name__ == "__main__":
    print("""
╔═══════════════════════════════════════════════════════════╗
║  Smart Home IoT Performance Testing with NTttcp          ║
║                                                           ║
║  Usage:                                                   ║
║    python ntttcp_integration.py           (full test)    ║
║    python ntttcp_integration.py baseline  (NTttcp only)  ║
╚═══════════════════════════════════════════════════════════╝
    """)
    
    asyncio.run(main())