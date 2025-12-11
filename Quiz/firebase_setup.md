# Firebase Cloud Integration Setup Guide

## Smart Greenhouse System - Remote Monitoring

This document provides instructions for setting up Firebase Realtime Database for cloud data storage and remote monitoring.

---

## Table of Contents

1. [Firebase Project Setup](#firebase-project-setup)
2. [Realtime Database Configuration](#realtime-database-configuration)
3. [Security Rules](#security-rules)
4. [Python Integration](#python-integration)
5. [Data Structure](#data-structure)
6. [Remote Monitoring](#remote-monitoring)
7. [Troubleshooting](#troubleshooting)

---

## Firebase Project Setup

### 1. Create Firebase Project

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Click **"Add project"**
3. Enter project name: `smart-greenhouse`
4. Disable Google Analytics (optional for this project)
5. Click **"Create project"**
6. Wait for project creation, then click **"Continue"**

### 2. Get Project Configuration

1. In Firebase Console, click the **gear icon** → **Project settings**
2. Scroll down to **"Your apps"** section
3. Click **Web app** icon (</>) to add a web app
4. Register app with nickname: `greenhouse-web`
5. Copy the configuration values, especially:
   - `databaseURL`: `https://your-project-id.firebaseio.com`

---

## Realtime Database Configuration

### 1. Create Realtime Database

1. In Firebase Console, navigate to **Build** → **Realtime Database**
2. Click **"Create Database"**
3. Select database location (choose closest to your region):
   - `asia-southeast1` for Asia
   - `us-central1` for Americas
   - `europe-west1` for Europe
4. Start in **"test mode"** initially (we'll configure security later)
5. Click **"Enable"**

### 2. Note Your Database URL

Your database URL will be in the format:
```
https://your-project-id-default-rtdb.asia-southeast1.firebasedatabase.app
```
or
```
https://your-project-id.firebaseio.com
```

---

## Security Rules

### Basic Security Rules (Development)

For development/testing, use these permissive rules:

```json
{
  "rules": {
    ".read": true,
    ".write": true
  }
}
```

### Production Security Rules (Recommended)

For production, use these more restrictive rules:

```json
{
  "rules": {
    "greenhouse": {
      "sensors": {
        ".read": true,
        ".write": true,
        ".validate": "newData.hasChildren(['temperature', 'humidity', 'soil_moisture', 'light_level', 'timestamp'])",
        "$reading": {
          "temperature": {
            ".validate": "newData.isNumber() && newData.val() >= -40 && newData.val() <= 80"
          },
          "humidity": {
            ".validate": "newData.isNumber() && newData.val() >= 0 && newData.val() <= 100"
          },
          "soil_moisture": {
            ".validate": "newData.isNumber() && newData.val() >= 0 && newData.val() <= 100"
          },
          "light_level": {
            ".validate": "newData.isNumber() && newData.val() >= 0"
          },
          "timestamp": {
            ".validate": "newData.isString()"
          }
        }
      },
      "actuators": {
        ".read": true,
        ".write": true,
        "pump": {
          ".validate": "newData.isBoolean()"
        },
        "fan": {
          ".validate": "newData.isBoolean()"
        },
        "light": {
          ".validate": "newData.isBoolean()"
        }
      },
      "status": {
        ".read": true,
        ".write": true
      },
      "alerts": {
        ".read": true,
        ".write": true,
        ".indexOn": ["timestamp", "type"]
      }
    }
  }
}
```

### How to Apply Security Rules

1. Go to Firebase Console → **Realtime Database** → **Rules** tab
2. Replace existing rules with your chosen ruleset
3. Click **"Publish"**

### Advanced Security with Authentication

For authenticated access (recommended for production):

```json
{
  "rules": {
    "greenhouse": {
      ".read": "auth != null",
      ".write": "auth != null && auth.token.admin === true",
      "sensors": {
        ".read": true,
        ".write": "auth != null"
      },
      "actuators": {
        ".read": true,
        ".write": "auth != null && auth.token.admin === true"
      }
    }
  }
}
```

---

## Python Integration

### 1. Update Configuration

Edit `config.py` with your Firebase URL:

```python
FIREBASE_CONFIG = {
    'url': 'https://your-project-id-default-rtdb.asia-southeast1.firebasedatabase.app',
    'timeout': 10,
    'enabled': True,
}
```

### 2. Test Firebase Connection

Create a test script:

```python
# test_firebase.py
import requests
import json
from datetime import datetime

FIREBASE_URL = "https://your-project-id-default-rtdb.asia-southeast1.firebasedatabase.app"

def test_write():
    """Test writing data to Firebase."""
    data = {
        'temperature': 25.5,
        'humidity': 65.0,
        'soil_moisture': 45.0,
        'light_level': 500,
        'timestamp': datetime.now().isoformat()
    }
    
    url = f"{FIREBASE_URL}/greenhouse/sensors.json"
    response = requests.post(url, json=data)
    
    if response.status_code == 200:
        print(f"✓ Write successful! Key: {response.json()['name']}")
        return True
    else:
        print(f"✗ Write failed: {response.status_code} - {response.text}")
        return False

def test_read():
    """Test reading data from Firebase."""
    url = f"{FIREBASE_URL}/greenhouse/sensors.json?limitToLast=1"
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✓ Read successful!")
        print(f"  Latest data: {json.dumps(data, indent=2)}")
        return True
    else:
        print(f"✗ Read failed: {response.status_code}")
        return False

def test_actuator_status():
    """Test updating actuator status."""
    status = {
        'pump': False,
        'fan': True,
        'light': False,
        'last_update': datetime.now().isoformat()
    }
    
    url = f"{FIREBASE_URL}/greenhouse/actuators.json"
    response = requests.put(url, json=status)
    
    if response.status_code == 200:
        print("✓ Actuator status updated!")
        return True
    else:
        print(f"✗ Status update failed: {response.status_code}")
        return False

if __name__ == "__main__":
    print("Testing Firebase Connection...")
    print("-" * 40)
    test_write()
    test_read()
    test_actuator_status()
    print("-" * 40)
    print("Tests complete!")
```

### 3. Firebase REST API Reference

| Operation | Method | URL | Body |
|-----------|--------|-----|------|
| Create | POST | `/path.json` | JSON data |
| Read | GET | `/path.json` | - |
| Update | PUT | `/path.json` | JSON data |
| Delete | DELETE | `/path.json` | - |
| Query | GET | `/path.json?orderBy="field"&limitToLast=10` | - |

---

## Data Structure

### Database Schema

```
greenhouse/
├── sensors/
│   ├── -NxYz123abc/
│   │   ├── temperature: 25.5
│   │   ├── humidity: 65.0
│   │   ├── soil_moisture: 45.0
│   │   ├── light_level: 500
│   │   └── timestamp: "2025-01-15T10:30:00"
│   └── -NxYz456def/
│       └── ...
├── actuators/
│   ├── pump: false
│   ├── fan: true
│   ├── light: false
│   └── last_update: "2025-01-15T10:30:00"
├── status/
│   ├── online: true
│   ├── last_heartbeat: "2025-01-15T10:30:00"
│   └── version: "1.0.0"
└── alerts/
    ├── -NxYz789ghi/
    │   ├── type: "high_temperature"
    │   ├── value: 35.5
    │   ├── message: "Temperature exceeded threshold"
    │   └── timestamp: "2025-01-15T10:30:00"
    └── ...
```

### Data Types

| Field | Type | Range/Format |
|-------|------|--------------|
| temperature | number | -40 to 80 (°C) |
| humidity | number | 0 to 100 (%) |
| soil_moisture | number | 0 to 100 (%) |
| light_level | number | 0 to 100000 (lux) |
| timestamp | string | ISO 8601 format |
| pump/fan/light | boolean | true/false |

---

## Remote Monitoring

### 1. Simple Web Dashboard (HTML)

Create `dashboard.html`:

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Smart Greenhouse Dashboard</title>
    <script src="https://www.gstatic.com/firebasejs/9.0.0/firebase-app-compat.js"></script>
    <script src="https://www.gstatic.com/firebasejs/9.0.0/firebase-database-compat.js"></script>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #eee;
            margin: 0;
            padding: 20px;
            min-height: 100vh;
        }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { text-align: center; color: #4ecca3; }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-top: 30px;
        }
        .card {
            background: rgba(255,255,255,0.1);
            border-radius: 15px;
            padding: 25px;
            text-align: center;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255,255,255,0.1);
        }
        .card h3 { margin: 0 0 15px 0; color: #4ecca3; }
        .value { font-size: 48px; font-weight: bold; }
        .unit { font-size: 18px; color: #888; }
        .status { padding: 5px 15px; border-radius: 20px; display: inline-block; margin-top: 10px; }
        .status.on { background: #4ecca3; color: #1a1a2e; }
        .status.off { background: #e74c3c; color: white; }
        #lastUpdate { text-align: center; color: #888; margin-top: 20px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🌱 Smart Greenhouse Dashboard</h1>
        
        <div class="grid">
            <div class="card">
                <h3>🌡️ Temperature</h3>
                <div class="value" id="temperature">--</div>
                <div class="unit">°C</div>
            </div>
            
            <div class="card">
                <h3>💧 Humidity</h3>
                <div class="value" id="humidity">--</div>
                <div class="unit">%</div>
            </div>
            
            <div class="card">
                <h3>🌿 Soil Moisture</h3>
                <div class="value" id="soilMoisture">--</div>
                <div class="unit">%</div>
            </div>
            
            <div class="card">
                <h3>☀️ Light Level</h3>
                <div class="value" id="lightLevel">--</div>
                <div class="unit">lux</div>
            </div>
        </div>
        
        <h2 style="text-align: center; margin-top: 40px; color: #4ecca3;">Actuator Status</h2>
        
        <div class="grid">
            <div class="card">
                <h3>💦 Water Pump</h3>
                <span class="status" id="pumpStatus">--</span>
            </div>
            
            <div class="card">
                <h3>🌀 Fan</h3>
                <span class="status" id="fanStatus">--</span>
            </div>
            
            <div class="card">
                <h3>💡 Grow Light</h3>
                <span class="status" id="lightStatus">--</span>
            </div>
        </div>
        
        <p id="lastUpdate">Last update: --</p>
    </div>

    <script>
        // Firebase configuration - Replace with your config
        const firebaseConfig = {
            databaseURL: "https://your-project-id-default-rtdb.asia-southeast1.firebasedatabase.app"
        };
        
        firebase.initializeApp(firebaseConfig);
        const database = firebase.database();
        
        // Listen for sensor data
        database.ref('greenhouse/sensors').limitToLast(1).on('value', (snapshot) => {
            const data = snapshot.val();
            if (data) {
                const key = Object.keys(data)[0];
                const reading = data[key];
                
                document.getElementById('temperature').textContent = reading.temperature?.toFixed(1) || '--';
                document.getElementById('humidity').textContent = reading.humidity?.toFixed(1) || '--';
                document.getElementById('soilMoisture').textContent = reading.soil_moisture?.toFixed(1) || '--';
                document.getElementById('lightLevel').textContent = reading.light_level || '--';
                document.getElementById('lastUpdate').textContent = 'Last update: ' + new Date(reading.timestamp).toLocaleString();
            }
        });
        
        // Listen for actuator status
        database.ref('greenhouse/actuators').on('value', (snapshot) => {
            const data = snapshot.val();
            if (data) {
                updateStatus('pumpStatus', data.pump);
                updateStatus('fanStatus', data.fan);
                updateStatus('lightStatus', data.light);
            }
        });
        
        function updateStatus(elementId, isOn) {
            const el = document.getElementById(elementId);
            el.textContent = isOn ? 'ON' : 'OFF';
            el.className = 'status ' + (isOn ? 'on' : 'off');
        }
    </script>
</body>
</html>
```

### 2. Host Dashboard on Firebase Hosting (Optional)

```bash
# Install Firebase CLI
npm install -g firebase-tools

# Login to Firebase
firebase login

# Initialize hosting
firebase init hosting

# Deploy dashboard
firebase deploy --only hosting
```

---

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| Connection timeout | Check Firebase URL, verify internet connection |
| Permission denied | Update security rules, check authentication |
| Data not appearing | Verify data structure matches rules validation |
| Slow updates | Check network latency, reduce update frequency |

### Debug Mode

Enable debug logging in your Python code:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Add to Firebase requests
response = requests.post(url, json=data, timeout=10)
print(f"Status: {response.status_code}")
print(f"Response: {response.text}")
```

### Check Database Status

1. Go to Firebase Console → Realtime Database
2. View the **Data** tab to see stored records
3. Check **Usage** tab for bandwidth/connections

---

## Cost Considerations

### Firebase Free Tier (Spark Plan)

| Resource | Free Limit |
|----------|------------|
| Simultaneous connections | 100 |
| GB stored | 1 GB |
| GB downloaded | 10 GB/month |
| Writes | Unlimited |

### Optimization Tips

1. **Limit data retention**: Delete old sensor readings
2. **Batch updates**: Send multiple readings at once
3. **Reduce frequency**: Sync every minute instead of every 5 seconds
4. **Compress data**: Use shorter field names if needed

```python
# Example: Delete readings older than 7 days
import requests
from datetime import datetime, timedelta

cutoff = (datetime.now() - timedelta(days=7)).isoformat()
url = f'{FIREBASE_URL}/greenhouse/sensors.json?orderBy="timestamp"&endAt="{cutoff}"'
old_data = requests.get(url).json()

for key in old_data:
    requests.delete(f'{FIREBASE_URL}/greenhouse/sensors/{key}.json')
```

---

*Document Version: 1.0*
*Last Updated: December 2025*

