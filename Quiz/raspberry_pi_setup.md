# Raspberry Pi Setup Guide

## Smart Greenhouse Monitoring and Control System

This document provides step-by-step instructions for setting up the Raspberry Pi hardware and software for the smart greenhouse system.

---

## Table of Contents

1. [Hardware Requirements](#hardware-requirements)
2. [Hardware Connections](#hardware-connections)
3. [Operating System Setup](#operating-system-setup)
4. [Software Installation](#software-installation)
5. [Database Setup](#database-setup)
6. [Service Configuration](#service-configuration)
7. [Testing](#testing)

---

## Hardware Requirements

### Main Components

| Component | Quantity | Description |
|-----------|----------|-------------|
| Raspberry Pi 5 | 1 | Main controller (Pi 4 also compatible) |
| DHT22 Sensor | 1 | Temperature and humidity sensor |
| Soil Moisture Sensor | 1 | Analog capacitive soil sensor |
| LDR (Photoresistor) | 1 | Light intensity sensor |
| MCP3008 ADC | 1 | 8-channel 10-bit ADC for analog sensors |
| 5V Relay Module | 3 | For controlling pump, fan, and light |
| Water Pump | 1 | 5V or 12V submersible pump |
| DC Fan | 1 | 5V or 12V ventilation fan |
| LED Grow Light | 1 | 12V LED strip or grow lamp |

### Supporting Components

| Component | Quantity | Description |
|-----------|----------|-------------|
| 10kΩ Resistor | 1 | For LDR voltage divider |
| 4.7kΩ Resistor | 1 | Optional pull-up for DHT22 |
| Breadboard | 1 | For prototyping connections |
| Jumper Wires | Various | Male-to-male, male-to-female |
| 5V/3A Power Supply | 1 | For Raspberry Pi |
| 12V Power Supply | 1 | For actuators (if using 12V devices) |
| MicroSD Card | 1 | 32GB+ Class 10 recommended |

---

## Hardware Connections

### GPIO Pin Mapping (BCM Numbering)

```
┌─────────────────────────────────────────────────────────────┐
│                    RASPBERRY PI GPIO HEADER                  │
├─────────────────────────────────────────────────────────────┤
│  Physical Pin │ BCM GPIO │ Function        │ Connection     │
├───────────────┼──────────┼─────────────────┼────────────────┤
│      1        │   3.3V   │ Power           │ DHT22, MCP3008 │
│      2        │   5V     │ Power           │ Relay VCC      │
│      4        │   5V     │ Power           │ Relay VCC      │
│      6        │   GND    │ Ground          │ DHT22 GND      │
│      7        │   GPIO4  │ Digital Input   │ DHT22 DATA     │
│      9        │   GND    │ Ground          │ Relay GND      │
│     11        │  GPIO17  │ Digital Output  │ Relay (Pump)   │
│     13        │  GPIO27  │ Digital Output  │ Relay (Fan)    │
│     14        │   GND    │ Ground          │ Relay GND      │
│     15        │  GPIO22  │ Digital Output  │ Relay (Light)  │
│     17        │   3.3V   │ Power           │ Sensors        │
│     19        │  GPIO10  │ SPI MOSI        │ MCP3008 DIN    │
│     20        │   GND    │ Ground          │ MCP3008 GND    │
│     21        │   GPIO9  │ SPI MISO        │ MCP3008 DOUT   │
│     23        │  GPIO11  │ SPI CLK         │ MCP3008 CLK    │
│     24        │   GPIO8  │ SPI CE0         │ MCP3008 CS     │
└───────────────┴──────────┴─────────────────┴────────────────┘
```

### DHT22 Sensor Wiring

```
DHT22 Pinout:
┌─────────┐
│  ┌───┐  │
│  │   │  │
│  └───┘  │
│ 1 2 3 4 │
└─────────┘
  │ │ │ │
  │ │ │ └── Pin 4: GND → RPi GND (Pin 6)
  │ │ └──── Pin 3: Not Connected
  │ └────── Pin 2: DATA → RPi GPIO4 (Pin 7)
  └──────── Pin 1: VCC → RPi 3.3V (Pin 1)

Optional: 4.7kΩ pull-up resistor between VCC and DATA
```

### MCP3008 ADC Wiring

```
MCP3008 Pinout:
        ┌───────┐
  CH0 ──┤1    16├── VDD (3.3V)
  CH1 ──┤2    15├── VREF (3.3V)
  CH2 ──┤3    14├── AGND
  CH3 ──┤4    13├── CLK (GPIO11)
  CH4 ──┤5    12├── DOUT (GPIO9)
  CH5 ──┤6    11├── DIN (GPIO10)
  CH6 ──┤7    10├── CS (GPIO8)
  CH7 ──┤8     9├── DGND
        └───────┘

Connections:
- Pin 16 (VDD) → RPi 3.3V
- Pin 15 (VREF) → RPi 3.3V
- Pin 14 (AGND) → RPi GND
- Pin 13 (CLK) → RPi GPIO11 (Pin 23)
- Pin 12 (DOUT) → RPi GPIO9 (Pin 21)
- Pin 11 (DIN) → RPi GPIO10 (Pin 19)
- Pin 10 (CS) → RPi GPIO8 (Pin 24)
- Pin 9 (DGND) → RPi GND
- Pin 1 (CH0) → Soil Moisture Sensor Output
- Pin 2 (CH1) → LDR Voltage Divider Output
```

### Soil Moisture Sensor

```
Soil Moisture Sensor → MCP3008:
- VCC → 3.3V
- GND → GND
- AO (Analog Out) → MCP3008 CH0 (Pin 1)
```

### LDR Light Sensor (Voltage Divider)

```
         3.3V
          │
         LDR
          │
          ├──────→ MCP3008 CH1 (Pin 2)
          │
        10kΩ
          │
         GND
```

### Relay Module Connections

```
Relay Module (3-Channel):
┌──────────────────────┐
│  VCC  GND  IN1 IN2 IN3 │
│   │    │    │   │   │  │
└───┼────┼────┼───┼───┼──┘
    │    │    │   │   │
    │    │    │   │   └── GPIO22 (Light)
    │    │    │   └────── GPIO27 (Fan)
    │    │    └────────── GPIO17 (Pump)
    │    └─────────────── RPi GND
    └──────────────────── RPi 5V

Actuator Connections (NO - Normally Open):
┌─────────────────────────────────────┐
│ Relay COM → External Power Supply + │
│ Relay NO  → Actuator +              │
│ Actuator - → External Power Supply -│
└─────────────────────────────────────┘
```

---

## Operating System Setup

### 1. Download and Flash Raspberry Pi OS

1. Download **Raspberry Pi Imager** from: https://www.raspberrypi.com/software/
2. Insert MicroSD card into computer
3. Open Raspberry Pi Imager
4. Choose OS: **Raspberry Pi OS (64-bit)**
5. Choose Storage: Select your MicroSD card
6. Click the **gear icon** to configure:
   - Set hostname: `greenhouse`
   - Enable SSH: Yes
   - Set username and password
   - Configure WiFi (optional)
   - Set timezone
7. Click **Write** and wait for completion

### 2. First Boot Configuration

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Set timezone (if not done during imaging)
sudo raspi-config
# Navigate to: Localisation Options → Timezone

# Enable SPI interface
sudo raspi-config
# Navigate to: Interface Options → SPI → Enable

# Enable I2C (optional, for future sensors)
sudo raspi-config
# Navigate to: Interface Options → I2C → Enable

# Reboot to apply changes
sudo reboot
```

### 3. Create Project Directory

```bash
# Create project directory
mkdir -p ~/greenhouse
cd ~/greenhouse

# Create log directory
sudo mkdir -p /var/log/greenhouse
sudo chown $USER:$USER /var/log/greenhouse
```

---

## Software Installation

### 1. Install System Dependencies

```bash
# Install Python and pip
sudo apt install -y python3 python3-pip python3-venv

# Install MariaDB
sudo apt install -y mariadb-server mariadb-client

# Install development libraries
sudo apt install -y python3-dev libmariadb-dev

# Install git (for version control)
sudo apt install -y git
```

### 2. Create Python Virtual Environment

```bash
cd ~/greenhouse

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip
```

### 3. Install Python Libraries

```bash
# Install required Python packages
pip install RPi.GPIO
pip install Adafruit_DHT
pip install spidev
pip install mysql-connector-python
pip install requests

# Create requirements.txt
cat > requirements.txt << EOF
RPi.GPIO>=0.7.1
Adafruit_DHT>=1.4.0
spidev>=3.5
mysql-connector-python>=8.0.0
requests>=2.28.0
EOF
```

### 4. Alternative DHT Library (if Adafruit_DHT fails)

```bash
# If Adafruit_DHT installation fails, use adafruit-circuitpython-dht
pip install adafruit-circuitpython-dht
sudo apt install -y libgpiod2
```

---

## Database Setup

### 1. Secure MariaDB Installation

```bash
# Run security script
sudo mysql_secure_installation

# Follow prompts:
# - Set root password
# - Remove anonymous users: Yes
# - Disallow root login remotely: Yes
# - Remove test database: Yes
# - Reload privilege tables: Yes
```

### 2. Create Database and User

```bash
# Login to MariaDB as root
sudo mysql -u root -p

# In MariaDB prompt, run:
```

```sql
-- Create database
CREATE DATABASE smart_greenhouse CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Create user
CREATE USER 'greenhouse'@'localhost' IDENTIFIED BY 'greenhouse_password';

-- Grant privileges
GRANT ALL PRIVILEGES ON smart_greenhouse.* TO 'greenhouse'@'localhost';

-- Apply changes
FLUSH PRIVILEGES;

-- Exit
EXIT;
```

### 3. Import Database Schema

```bash
# Import the database schema
mysql -u greenhouse -p smart_greenhouse < database_schema.sql

# Verify tables were created
mysql -u greenhouse -p -e "USE smart_greenhouse; SHOW TABLES;"
```

---

## Service Configuration

### 1. Create Systemd Service

```bash
sudo nano /etc/systemd/system/greenhouse.service
```

Add the following content:

```ini
[Unit]
Description=Smart Greenhouse Monitoring System
After=network.target mariadb.service
Wants=mariadb.service

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/greenhouse
Environment="PATH=/home/pi/greenhouse/venv/bin"
ExecStart=/home/pi/greenhouse/venv/bin/python smart_greenhouse.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 2. Enable and Start Service

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable greenhouse.service

# Start service
sudo systemctl start greenhouse.service

# Check status
sudo systemctl status greenhouse.service
```

### 3. View Logs

```bash
# View service logs
sudo journalctl -u greenhouse.service -f

# View application logs
tail -f /var/log/greenhouse/greenhouse.log
```

---

## Testing

### 1. Test GPIO Pins

```python
# test_gpio.py
import RPi.GPIO as GPIO
import time

GPIO.setmode(GPIO.BCM)
GPIO.setup(17, GPIO.OUT)  # Pump relay

print("Testing GPIO 17 (Pump Relay)...")
GPIO.output(17, GPIO.HIGH)
print("Relay ON")
time.sleep(2)
GPIO.output(17, GPIO.LOW)
print("Relay OFF")

GPIO.cleanup()
print("Test complete!")
```

### 2. Test DHT22 Sensor

```python
# test_dht22.py
import Adafruit_DHT

sensor = Adafruit_DHT.DHT22
pin = 4

humidity, temperature = Adafruit_DHT.read_retry(sensor, pin)

if humidity is not None and temperature is not None:
    print(f"Temperature: {temperature:.1f}°C")
    print(f"Humidity: {humidity:.1f}%")
else:
    print("Failed to read DHT22 sensor!")
```

### 3. Test MCP3008 ADC

```python
# test_adc.py
import spidev

spi = spidev.SpiDev()
spi.open(0, 0)
spi.max_speed_hz = 1350000

def read_adc(channel):
    adc = spi.xfer2([1, (8 + channel) << 4, 0])
    value = ((adc[1] & 3) << 8) + adc[2]
    return value

print(f"Soil Moisture (CH0): {read_adc(0)}")
print(f"Light Level (CH1): {read_adc(1)}")

spi.close()
```

### 4. Test Database Connection

```python
# test_db.py
import mysql.connector

config = {
    'host': 'localhost',
    'user': 'greenhouse',
    'password': 'greenhouse_password',
    'database': 'smart_greenhouse'
}

try:
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    cursor.execute("SELECT VERSION()")
    version = cursor.fetchone()
    print(f"Database connected! MariaDB version: {version[0]}")
    conn.close()
except Exception as e:
    print(f"Database connection failed: {e}")
```

---

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| DHT22 returns None | Check wiring, add pull-up resistor |
| SPI not working | Enable SPI in raspi-config, reboot |
| Database connection refused | Check MariaDB service is running |
| Permission denied on GPIO | Run as root or add user to gpio group |
| Relay not switching | Check relay is active-low/high, verify wiring |

### Useful Commands

```bash
# Check if SPI is enabled
ls /dev/spi*

# Check GPIO status
gpio readall

# Check MariaDB status
sudo systemctl status mariadb

# Test network connectivity
ping -c 3 google.com
```

---

## Safety Notes

1. **Power**: Always disconnect power before modifying wiring
2. **Voltage**: Never connect 5V signals directly to GPIO (3.3V max)
3. **Current**: Use relays for high-current loads, not GPIO directly
4. **Water**: Keep electronics away from water sources
5. **Grounding**: Ensure common ground between Pi and external power supplies

---

*Document Version: 1.0*
*Last Updated: December 2025*

