#!/usr/bin/env python3
"""
Raspberry Pi 5 - Sends TDS & Temperature to Firebase
Optimized for efficient serial communication with Arduino
Install: pip install pyserial requests
"""

import serial
import requests
import time
import logging
from datetime import datetime
from threading import Thread

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Config
PORT = '/dev/ttyUSB0'  # or '/dev/ttyACM0'
BAUD = 115200  # Optimized baud rate matching Arduino
FIREBASE_URL = "https://embed-water-finals-default-rtdb.asia-southeast1.firebasedatabase.app"
FIREBASE_TIMEOUT = 5  # seconds
RECONNECT_DELAY = 5  # seconds
MAX_RETRIES = 3

def get_water_quality(tds):
    """Classify water quality based on TDS value."""
    if tds < 50: return "Excellent"
    elif tds < 150: return "Good"
    elif tds < 250: return "Fair"
    elif tds < 500: return "Poor"
    else: return "Unacceptable"

def send_to_firebase(temp, tds, quality):
    """Send sensor data to Firebase with retry logic."""
    data = {
        "temperature": temp,
        "tds": tds,
        "quality": quality,
        "timestamp": datetime.now().isoformat()
    }
    
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.put(
                f"{FIREBASE_URL}/sensor_data.json", 
                json=data, 
                timeout=FIREBASE_TIMEOUT
            )
            response.raise_for_status()
            return True
        except requests.exceptions.Timeout:
            logger.warning(f"Firebase timeout (attempt {attempt + 1}/{MAX_RETRIES})")
        except requests.exceptions.RequestException as e:
            logger.warning(f"Firebase error (attempt {attempt + 1}/{MAX_RETRIES}): {e}")
        
        if attempt < MAX_RETRIES - 1:
            time.sleep(0.5)
    
    return False

def connect_serial(port, baud):
    """Establish serial connection with error handling."""
    for attempt in range(MAX_RETRIES):
        try:
            ser = serial.Serial(port, baud, timeout=2)
            time.sleep(1)  # Wait for Arduino to initialize
            logger.info(f"Connected to {port} at {baud} baud")
            return ser
        except serial.SerialException as e:
            logger.error(f"Connection attempt {attempt + 1}/{MAX_RETRIES} failed: {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(RECONNECT_DELAY)
    
    return None

def parse_sensor_data(line):
    """Parse comma-separated sensor data from Arduino."""
    try:
        parts = line.strip().split(',')
        if len(parts) != 3:
            return None
        
        temp = float(parts[0])
        tds = float(parts[1])
        raw_adc = int(parts[2])
        
        # Validate ranges
        if temp < -50 or temp > 150:
            logger.warning(f"Temperature out of range: {temp}")
            return None
        if tds < 0 or tds > 2000:
            logger.warning(f"TDS out of range: {tds}")
            return None
        
        return (temp, tds, raw_adc)
    except (ValueError, IndexError) as e:
        logger.debug(f"Parse error: {e}")
        return None

def main():
    print("=" * 60)
    print("  ARDUINO SENSOR MONITOR + FIREBASE (RPi 5 Optimized)")
    print("=" * 60)
    logger.info(f"Connecting to {PORT}...")
    
    ser = connect_serial(PORT, BAUD)
    if not ser:
        logger.error("Failed to connect to Arduino")
        return
    
    print("Connected!\n")
    error_count = 0
    
    try:
        while True:
            try:
                if ser.in_waiting > 0:
                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    
                    # Skip empty lines
                    if not line:
                        continue
                    
                    # Check for error state
                    if "ERR" in line:
                        logger.warning("Arduino sensor error detected")
                        continue
                    
                    # Parse sensor data
                    result = parse_sensor_data(line)
                    if result is None:
                        error_count += 1
                        if error_count > 10:
                            logger.warning("Too many parse errors, may need to reconnect")
                            error_count = 0
                        continue
                    
                    error_count = 0
                    temp, tds, raw_adc = result
                    quality = get_water_quality(tds)
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    
                    # Send to Firebase
                    sent = send_to_firebase(temp, tds, quality)
                    status = "✓" if sent else "✗"
                    
                    print(f"[{timestamp}] Temp: {temp:6.2f}°C | TDS: {tds:7.2f} ppm | {quality:12} | ADC: {raw_adc:4} | Firebase: {status}")
                
                time.sleep(0.05)  # Reduced polling interval
            
            except UnicodeDecodeError:
                logger.debug("Unicode decode error, skipping line")
                continue
    
    except KeyboardInterrupt:
        print("\n\nStopped by user.")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    finally:
        if ser and ser.is_open:
            ser.close()
            logger.info("Serial connection closed")

if __name__ == "__main__":
    main()

