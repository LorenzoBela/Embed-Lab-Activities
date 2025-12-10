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
import glob
import csv
import os
from datetime import datetime
from threading import Thread

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Data history configuration
HISTORY_DIR = "sensor_history"
HISTORY_FILE = os.path.join(HISTORY_DIR, f"sensor_data_{datetime.now().strftime('%Y%m%d')}.csv")

# Ensure history directory exists
if not os.path.exists(HISTORY_DIR):
    os.makedirs(HISTORY_DIR)
    logger.info(f"Created history directory: {HISTORY_DIR}")

# Initialize CSV file with headers if it doesn't exist
if not os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Timestamp', 'Temperature (°C)', 'TDS (ppm)', 'ADC Value', 'Water Quality', 'Firebase Status'])
    logger.info(f"Created new history file: {HISTORY_FILE}")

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

def find_serial_ports():
    """Detect available serial ports."""
    if __import__('platform').system() == 'Linux':
        # Linux: check /dev/tty* ports
        ports = glob.glob('/dev/tty[A-Za-z]*')
    elif __import__('platform').system() == 'Darwin':
        # macOS: check /dev/cu.* ports
        ports = glob.glob('/dev/cu.*')
    else:
        # Windows: check COM ports
        ports = ['COM%s' % (i + 1) for i in range(256)]
        ports = [p for p in ports if serial.Serial(p, timeout=0.1).in_waiting is not None]
    
    return ports

def detect_arduino_port(preferred_port=None):
    """Automatically detect Arduino serial port."""
    # Try preferred port first
    if preferred_port:
        try:
            ser = serial.Serial(preferred_port, BAUD, timeout=1)
            time.sleep(0.5)
            ser.close()
            logger.info(f"Detected Arduino on {preferred_port}")
            return preferred_port
        except:
            logger.warning(f"Preferred port {preferred_port} not available")
    
    # Try common Arduino ports
    arduino_ports = ['/dev/ttyUSB0', '/dev/ttyUSB1', '/dev/ttyACM0', '/dev/ttyACM1', 
                     'COM3', 'COM4', 'COM5', 'COM6']
    
    for port in arduino_ports:
        try:
            logger.debug(f"Trying port {port}...")
            ser = serial.Serial(port, BAUD, timeout=0.5)
            time.sleep(0.5)
            ser.close()
            logger.info(f"Found Arduino on {port}")
            return port
        except:
            continue
    
    # List all available ports for user reference
    available = find_serial_ports()
    logger.error(f"Could not find Arduino. Available ports: {available}")
    
    return None

def send_to_firebase(temp, tds, quality):
    """Send sensor data to Firebase with retry logic."""
    timestamp = datetime.now().isoformat()
    data = {
        "temperature": temp,
        "tds": tds,
        "quality": quality,
        "timestamp": timestamp
    }
    
    for attempt in range(MAX_RETRIES):
        try:
            # Send current reading (overwrites latest)
            requests.put(
                f"{FIREBASE_URL}/sensor_data/current.json", 
                json=data, 
                timeout=FIREBASE_TIMEOUT
            )
            
            # Send to history log (appends with timestamp key)
            response = requests.post(
                f"{FIREBASE_URL}/sensor_history.json", 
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

def log_to_history(temp, tds, raw_adc, quality, firebase_status):
    """Log sensor data to CSV history file."""
    try:
        with open(HISTORY_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            status = "✓ Sent" if firebase_status else "✗ Failed"
            writer.writerow([timestamp, f"{temp:.2f}", f"{tds:.2f}", raw_adc, quality, status])
    except Exception as e:
        logger.error(f"Failed to write to history file: {e}")

def connect_serial(port, baud):
    """Establish serial connection with error handling and synchronization."""
    for attempt in range(MAX_RETRIES):
        try:
            ser = serial.Serial(port, baud, timeout=2)
            time.sleep(1.5)  # Wait for Arduino to initialize
            
            # Flush any garbage data from buffer
            ser.reset_input_buffer()
            ser.reset_output_buffer()
            
            # Wait for READY signal from Arduino
            logger.info("Waiting for Arduino sync signal...")
            sync_timeout = time.time() + 5
            while time.time() < sync_timeout:
                if ser.in_waiting > 0:
                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    if "READY" in line:
                        logger.info(f"Connected to {port} at {baud} baud - Arduino ready!")
                        return ser
            
            logger.warning(f"Sync timeout on {port}, retrying...")
            ser.close()
            
        except serial.SerialException as e:
            logger.error(f"Connection attempt {attempt + 1}/{MAX_RETRIES} failed: {e}")
        
        if attempt < MAX_RETRIES - 1:
            time.sleep(RECONNECT_DELAY)
    
    return None

def parse_sensor_data(line):
    """Parse comma-separated sensor data from Arduino with robust error handling."""
    try:
        # Clean the line
        line = line.strip()
        if not line:
            return None
        
        # Check for error marker
        if line == "ERR" or "ERR" in line:
            return None
        
        parts = line.split(',')
        if len(parts) != 3:
            logger.debug(f"Expected 3 fields, got {len(parts)}: {line}")
            return None
        
        temp = float(parts[0])
        tds = float(parts[1])
        raw_adc = int(float(parts[2]))  # Convert to float first in case of decimals
        
        # Validate ranges
        if temp < -50 or temp > 150:
            logger.debug(f"Temperature out of range: {temp}")
            return None
        if tds < 0 or tds > 2000:
            logger.debug(f"TDS out of range: {tds}")
            return None
        if raw_adc < 0 or raw_adc > 1023:
            logger.debug(f"ADC out of range: {raw_adc}")
            return None
        
        return (temp, tds, raw_adc)
    except (ValueError, IndexError) as e:
        logger.debug(f"Parse error on line '{line}': {e}")
        return None

def main():
    print("=" * 60)
    print("  ARDUINO SENSOR MONITOR + FIREBASE (RPi 5 Optimized)")
    print("=" * 60)
    
    # Auto-detect port
    detected_port = detect_arduino_port(PORT)
    if not detected_port:
        return
    
    logger.info(f"Connecting to {detected_port}...")
    
    ser = connect_serial(detected_port, BAUD)
    if not ser:
        logger.error("Failed to connect to Arduino")
        return
    
    print("Connected!\n")
    error_count = 0
    consecutive_errors = 0
    
    try:
        while True:
            try:
                if ser.in_waiting > 0:
                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    
                    # Skip empty lines
                    if not line:
                        continue
                    
                    # Parse sensor data
                    result = parse_sensor_data(line)
                    if result is None:
                        consecutive_errors += 1
                        if consecutive_errors > 15:  # Increased threshold
                            logger.warning(f"Too many parse errors ({consecutive_errors}), attempting to resync...")
                            # Flush buffer and wait for next READY
                            ser.reset_input_buffer()
                            consecutive_errors = 0
                        continue
                    
                    consecutive_errors = 0  # Reset on successful parse
                    temp, tds, raw_adc = result
                    quality = get_water_quality(tds)
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    
                    # Send to Firebase
                    sent = send_to_firebase(temp, tds, quality)
                    status = "✓" if sent else "✗"
                    
                    # Log to history file
                    log_to_history(temp, tds, raw_adc, quality, sent)
                    
                    print(f"[{timestamp}] Temp: {temp:6.2f}°C | TDS: {tds:7.2f} ppm | {quality:12} | ADC: {raw_adc:4} | Firebase: {status}")
                
                time.sleep(0.05)  # Reduced polling interval
            
            except UnicodeDecodeError:
                logger.debug("Unicode decode error, skipping line")
                continue
            except Exception as e:
                logger.error(f"Error in read loop: {e}")
                consecutive_errors += 1
                time.sleep(0.1)
    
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

