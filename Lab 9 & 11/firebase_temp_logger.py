"""
DS18B20 Temperature Sensor Logger for Raspberry Pi 5
Logs temperature data to Firebase Realtime Database
"""

import time
import os
import glob
from datetime import datetime

# Firebase REST API - no additional packages needed
import urllib.request
import urllib.error
import json

# Firebase Configuration
FIREBASE_URL = "https://embed-water-finals-default-rtdb.asia-southeast1.firebasedatabase.app"

# DS18B20 Sensor Configuration
# The DS18B20 sensor uses the 1-Wire protocol
BASE_DIR = '/sys/bus/w1/devices/'
DEVICE_FOLDER = glob.glob(BASE_DIR + '28*')  # DS18B20 devices start with 28

def setup_sensor():
    """
    Initialize the 1-Wire interface for DS18B20.
    Make sure to enable 1-Wire in raspi-config or add 'dtoverlay=w1-gpio' to /boot/config.txt
    """
    # Load 1-Wire kernel modules (run once at boot or manually)
    os.system('modprobe w1-gpio')
    os.system('modprobe w1-therm')
    
    # Wait for sensor to be detected
    time.sleep(1)
    
    # Find sensor device
    device_folders = glob.glob(BASE_DIR + '28*')
    if not device_folders:
        print("No DS18B20 sensor found!")
        print("Make sure:")
        print("1. The sensor is properly connected (VCC, GND, DATA with 4.7k pull-up)")
        print("2. 1-Wire is enabled in /boot/config.txt (dtoverlay=w1-gpio)")
        print("3. Reboot after enabling 1-Wire")
        return None
    
    device_file = device_folders[0] + '/w1_slave'
    print(f"Found sensor at: {device_folders[0]}")
    return device_file

def read_temp_raw(device_file):
    """Read raw temperature data from sensor file"""
    try:
        with open(device_file, 'r') as f:
            lines = f.readlines()
        return lines
    except Exception as e:
        print(f"Error reading sensor: {e}")
        return None

def read_temperature(device_file):
    """
    Read and parse temperature from DS18B20 sensor.
    Returns temperature in Celsius and Fahrenheit.
    """
    lines = read_temp_raw(device_file)
    if lines is None:
        return None, None
    
    # Wait for valid reading (CRC check)
    attempts = 0
    while lines[0].strip()[-3:] != 'YES' and attempts < 10:
        time.sleep(0.2)
        lines = read_temp_raw(device_file)
        attempts += 1
    
    if attempts >= 10:
        print("Failed to get valid reading from sensor")
        return None, None
    
    # Parse temperature value
    equals_pos = lines[1].find('t=')
    if equals_pos != -1:
        temp_string = lines[1][equals_pos + 2:]
        temp_celsius = float(temp_string) / 1000.0
        temp_fahrenheit = temp_celsius * 9.0 / 5.0 + 32.0
        return round(temp_celsius, 2), round(temp_fahrenheit, 2)
    
    return None, None

def send_to_firebase(data, path="temperature_logs"):
    """
    Send data to Firebase Realtime Database using REST API.
    Uses POST to create a new entry with auto-generated key.
    """
    url = f"{FIREBASE_URL}/{path}.json"
    
    try:
        # Convert data to JSON
        json_data = json.dumps(data).encode('utf-8')
        
        # Create request
        request = urllib.request.Request(
            url,
            data=json_data,
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        
        # Send request
        with urllib.request.urlopen(request, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"Data sent successfully! Key: {result.get('name', 'unknown')}")
            return True
            
    except urllib.error.URLError as e:
        print(f"Network error: {e}")
        return False
    except Exception as e:
        print(f"Error sending to Firebase: {e}")
        return False

def update_current_reading(data, path="current_reading"):
    """
    Update the current reading in Firebase (overwrites previous).
    Useful for displaying the latest reading on a dashboard.
    """
    url = f"{FIREBASE_URL}/{path}.json"
    
    try:
        json_data = json.dumps(data).encode('utf-8')
        
        request = urllib.request.Request(
            url,
            data=json_data,
            headers={'Content-Type': 'application/json'},
            method='PUT'  # PUT to overwrite
        )
        
        with urllib.request.urlopen(request, timeout=10) as response:
            return True
            
    except Exception as e:
        print(f"Error updating current reading: {e}")
        return False

def create_temperature_record(temp_c, temp_f, sensor_id="DS18B20_01"):
    """Create a structured data record for Firebase"""
    now = datetime.now()
    
    return {
        "sensor_id": sensor_id,
        "temperature_celsius": temp_c,
        "temperature_fahrenheit": temp_f,
        "timestamp": now.isoformat(),
        "timestamp_unix": int(now.timestamp()),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "device": "Raspberry Pi 5",
        "location": "Lab"  # Customize as needed
    }

def main():
    """Main logging loop"""
    print("=" * 50)
    print("DS18B20 Temperature Logger - Firebase Edition")
    print("=" * 50)
    print(f"Firebase URL: {FIREBASE_URL}")
    print()
    
    # Setup sensor
    device_file = setup_sensor()
    if device_file is None:
        print("\nRunning in DEMO MODE (no sensor connected)")
        print("Will send simulated data to Firebase")
        demo_mode = True
    else:
        demo_mode = False
    
    # Logging interval in seconds
    LOG_INTERVAL = 10  # Adjust as needed (e.g., 60 for once per minute)
    
    print(f"\nLogging interval: {LOG_INTERVAL} seconds")
    print("Press Ctrl+C to stop\n")
    print("-" * 50)
    
    reading_count = 0
    
    try:
        while True:
            reading_count += 1
            
            # Read temperature
            if demo_mode:
                # Simulated data for testing without sensor
                import random
                temp_c = round(25.0 + random.uniform(-5, 5), 2)
                temp_f = round(temp_c * 9.0 / 5.0 + 32.0, 2)
            else:
                temp_c, temp_f = read_temperature(device_file)
            
            if temp_c is not None:
                # Create record
                record = create_temperature_record(temp_c, temp_f)
                
                # Display reading
                print(f"[{record['time']}] Reading #{reading_count}")
                print(f"  Temperature: {temp_c}°C / {temp_f}°F")
                
                # Send to Firebase (log entry)
                if send_to_firebase(record):
                    print("  ✓ Logged to Firebase")
                
                # Update current reading
                if update_current_reading(record):
                    print("  ✓ Current reading updated")
                
                print("-" * 50)
            else:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Failed to read temperature")
            
            # Wait for next reading
            time.sleep(LOG_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n\nLogging stopped by user")
        print(f"Total readings logged: {reading_count}")

if __name__ == "__main__":
    main()
