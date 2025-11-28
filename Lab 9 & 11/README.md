# DS18B20 Temperature Logger for Firebase - Raspberry Pi 5

## Overview
This project logs temperature data from a DS18B20 sensor to Firebase Realtime Database.

## Hardware Setup

### Components Needed:
- Raspberry Pi 5
- DS18B20 Temperature Sensor (waterproof version recommended)
- 4.7kΩ resistor (pull-up resistor)
- Jumper wires

### Wiring Diagram:
```
DS18B20          Raspberry Pi 5
─────────        ──────────────
VCC (Red)   →    3.3V (Pin 1)
GND (Black) →    GND (Pin 6)
DATA (Yellow) →  GPIO4 (Pin 7)

Important: Connect a 4.7kΩ resistor between VCC and DATA
```

### Pin Layout:
```
┌─────────────────────────────────┐
│ ● 3.3V (Pin 1)  ● 5V (Pin 2)   │
│ ● SDA (Pin 3)   ● 5V (Pin 4)   │
│ ● SCL (Pin 5)   ● GND (Pin 6)  │
│ ● GPIO4 (Pin 7) ● TXD (Pin 8)  │
│ ...                             │
└─────────────────────────────────┘
```

## Software Setup

### 1. Enable 1-Wire Interface

Option A - Using raspi-config:
```bash
sudo raspi-config
# Navigate to: Interface Options → 1-Wire → Enable
sudo reboot
```

Option B - Manual edit:
```bash
sudo nano /boot/config.txt
# Add this line at the end:
dtoverlay=w1-gpio
# Save and reboot
sudo reboot
```

### 2. Verify Sensor Detection

After reboot, check if sensor is detected:
```bash
ls /sys/bus/w1/devices/
# You should see a folder starting with "28-" (e.g., 28-0000075a1234)
```

Read raw temperature:
```bash
cat /sys/bus/w1/devices/28-*/w1_slave
# Output shows temperature as t=XXXXX (divide by 1000 for Celsius)
```

### 3. Firebase Setup

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Open your project: `embed-water-finals`
3. Go to Realtime Database
4. Set database rules (for testing):
```json
{
  "rules": {
    ".read": true,
    ".write": true
  }
}
```
⚠️ **Warning**: These rules allow anyone to read/write. For production, use proper authentication.

## Running the Logger

### Test Firebase Connection:
```bash
python3 test_firebase.py
```

### Start Temperature Logging:
```bash
python3 firebase_temp_logger.py
```

### Run at Startup (optional):
Add to crontab:
```bash
crontab -e
# Add this line:
@reboot python3 /home/pi/firebase_temp_logger.py &
```

Or create a systemd service:
```bash
sudo nano /etc/systemd/system/templogger.service
```

Add:
```ini
[Unit]
Description=Temperature Logger Service
After=network.target

[Service]
ExecStart=/usr/bin/python3 /home/pi/firebase_temp_logger.py
WorkingDirectory=/home/pi
Restart=always
User=pi

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable templogger
sudo systemctl start templogger
```

## Firebase Data Structure

The logger creates this structure in your database:

```
embed-water-finals-default-rtdb/
├── temperature_logs/
│   ├── -NxxxYyyy1/
│   │   ├── sensor_id: "DS18B20_01"
│   │   ├── temperature_celsius: 25.5
│   │   ├── temperature_fahrenheit: 77.9
│   │   ├── timestamp: "2025-11-28T14:30:00"
│   │   ├── timestamp_unix: 1732804200
│   │   ├── date: "2025-11-28"
│   │   ├── time: "14:30:00"
│   │   ├── device: "Raspberry Pi 5"
│   │   └── location: "Lab"
│   └── -NxxxYyyy2/
│       └── ...
├── current_reading/
│   ├── sensor_id: "DS18B20_01"
│   ├── temperature_celsius: 25.5
│   └── ... (latest reading)
└── test/
    └── ... (test data)
```

## Troubleshooting

### Sensor not detected:
1. Check wiring connections
2. Verify 1-Wire is enabled: `lsmod | grep w1`
3. Check for the device: `ls /sys/bus/w1/devices/`

### Firebase connection failed:
1. Check internet connection: `ping google.com`
2. Verify Firebase URL is correct
3. Check Firebase database rules allow writing

### Permission denied:
```bash
sudo python3 firebase_temp_logger.py
```

## Customization

Edit `firebase_temp_logger.py` to change:
- `LOG_INTERVAL`: Time between readings (default: 10 seconds)
- `location`: Your sensor location
- `sensor_id`: Unique identifier for multiple sensors

## Firebase URL
```
https://embed-water-finals-default-rtdb.asia-southeast1.firebasedatabase.app/
```
