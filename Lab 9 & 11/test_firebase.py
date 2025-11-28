"""
Simple Firebase Test Script
Tests connection to your Firebase Realtime Database
"""

import urllib.request
import urllib.error
import json
from datetime import datetime

# Your Firebase URL
FIREBASE_URL = "https://embed-water-finals-default-rtdb.asia-southeast1.firebasedatabase.app"

def test_write():
    """Test writing data to Firebase"""
    print("Testing Firebase connection...")
    print(f"URL: {FIREBASE_URL}")
    print()
    
    # Create test data
    test_data = {
        "message": "Hello from Raspberry Pi 5!",
        "timestamp": datetime.now().isoformat(),
        "test_temperature_celsius": 25.5,
        "test_temperature_fahrenheit": 77.9,
        "device": "Raspberry Pi 5",
        "sensor": "DS18B20"
    }
    
    url = f"{FIREBASE_URL}/test.json"
    
    try:
        # Convert to JSON
        json_data = json.dumps(test_data).encode('utf-8')
        
        # Create and send request
        request = urllib.request.Request(
            url,
            data=json_data,
            headers={'Content-Type': 'application/json'},
            method='PUT'
        )
        
        with urllib.request.urlopen(request, timeout=10) as response:
            result = response.read().decode('utf-8')
            print("✓ SUCCESS! Data written to Firebase")
            print(f"Response: {result}")
            return True
            
    except urllib.error.HTTPError as e:
        print(f"✗ HTTP Error: {e.code} - {e.reason}")
        if e.code == 401:
            print("  Authentication required. Check Firebase rules.")
        return False
    except urllib.error.URLError as e:
        print(f"✗ Network Error: {e.reason}")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def test_read():
    """Test reading data from Firebase"""
    print("\nTesting read from Firebase...")
    
    url = f"{FIREBASE_URL}/test.json"
    
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            print("✓ SUCCESS! Data read from Firebase")
            print(f"Data: {json.dumps(data, indent=2)}")
            return True
            
    except Exception as e:
        print(f"✗ Error reading: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Firebase Connection Test")
    print("=" * 50)
    print()
    
    # Test write
    write_ok = test_write()
    
    # Test read
    if write_ok:
        test_read()
    
    print()
    print("=" * 50)
    if write_ok:
        print("Firebase is working! You can run firebase_temp_logger.py")
    else:
        print("Check your Firebase configuration and internet connection")
    print("=" * 50)
