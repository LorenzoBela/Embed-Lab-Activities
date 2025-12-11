"""
============================================================
SMART GREENHOUSE SYSTEM - CONFIGURATION FILE
============================================================
This module contains all configuration settings for the smart
greenhouse monitoring and control system.

Author: Smart Greenhouse Project
Version: 1.0
============================================================
"""

# ============================================================
# GPIO PIN CONFIGURATION (BCM Numbering)
# ============================================================

# DHT22 Temperature/Humidity Sensor
DHT_SENSOR_PIN = 4  # GPIO 4 (Physical Pin 7)
DHT_SENSOR_TYPE = 22  # DHT22 sensor type for Adafruit library

# MCP3008 ADC Configuration (SPI)
MCP3008_CLK = 11   # GPIO 11 - SCLK (Physical Pin 23)
MCP3008_MISO = 9   # GPIO 9  - MISO (Physical Pin 21)
MCP3008_MOSI = 10  # GPIO 10 - MOSI (Physical Pin 19)
MCP3008_CS = 8     # GPIO 8  - CE0  (Physical Pin 24)

# MCP3008 Channel Assignments
SOIL_MOISTURE_CHANNEL = 0  # CH0 - Soil Moisture Sensor
LIGHT_SENSOR_CHANNEL = 1   # CH1 - LDR Light Sensor

# Relay Output Pins (Active LOW by default)
RELAY_PUMP_PIN = 17   # GPIO 17 (Physical Pin 11) - Water Pump
RELAY_FAN_PIN = 27    # GPIO 27 (Physical Pin 13) - Ventilation Fan
RELAY_LIGHT_PIN = 22  # GPIO 22 (Physical Pin 15) - Grow Light

# Relay Configuration
RELAY_ACTIVE_LOW = True  # Set to False if using active-high relays

# ============================================================
# SENSOR THRESHOLDS
# ============================================================

# Soil Moisture Thresholds (percentage 0-100)
SOIL_MOISTURE_LOW = 30.0   # Below this: Turn ON pump
SOIL_MOISTURE_HIGH = 70.0  # Above this: Turn OFF pump (hysteresis)

# Temperature Thresholds (Celsius)
TEMPERATURE_HIGH = 30.0    # Above this: Turn ON fan
TEMPERATURE_LOW = 18.0     # Below this: Turn OFF fan
TEMPERATURE_CRITICAL = 35.0  # Critical high temperature alert

# Humidity Thresholds (percentage)
HUMIDITY_LOW = 40.0        # Below this: Alert (too dry)
HUMIDITY_HIGH = 80.0       # Above this: Alert (too humid)

# Light Level Thresholds (lux - approximate after conversion)
LIGHT_LEVEL_LOW = 200      # Below this: Turn ON grow light
LIGHT_LEVEL_HIGH = 600     # Above this: Turn OFF grow light
LIGHT_LEVEL_DARK = 50      # Night detection threshold

# ============================================================
# SENSOR CALIBRATION
# ============================================================

# Soil Moisture Sensor Calibration
# Raw ADC values from MCP3008 (0-1023)
SOIL_DRY_VALUE = 800       # ADC reading when soil is completely dry
SOIL_WET_VALUE = 300       # ADC reading when soil is saturated

# LDR Light Sensor Calibration
# These values depend on your specific LDR and resistor values
LDR_DARK_VALUE = 900       # ADC reading in darkness
LDR_BRIGHT_VALUE = 100     # ADC reading in bright light
LDR_REFERENCE_LUX = 1000   # Reference lux value for calibration

# DHT22 Temperature Offset (for calibration)
TEMPERATURE_OFFSET = 0.0   # Add/subtract to calibrate temperature reading
HUMIDITY_OFFSET = 0.0      # Add/subtract to calibrate humidity reading

# ============================================================
# TIMING CONFIGURATION
# ============================================================

# Sensor Reading Interval (seconds)
SAMPLE_INTERVAL = 5        # How often to read sensors (default: 5 seconds)

# Actuator Debounce Time (seconds)
ACTUATOR_MIN_INTERVAL = 30  # Minimum time between actuator state changes

# Cloud Sync Interval (seconds)
SYNC_INTERVAL = 60         # How often to attempt cloud sync
SYNC_RETRY_DELAY = 10      # Delay between sync retries
SYNC_MAX_RETRIES = 3       # Maximum sync retry attempts

# Database Commit Interval
DB_COMMIT_INTERVAL = 10    # Commit to database every N readings

# ============================================================
# DATABASE CONFIGURATION (MariaDB)
# ============================================================

DATABASE_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'greenhouse',
    'password': 'greenhouse_password',  # Change in production!
    'database': 'smart_greenhouse',
    'charset': 'utf8mb4',
    'autocommit': False,
    'pool_name': 'greenhouse_pool',
    'pool_size': 5
}

# Alternative: Use environment variables for sensitive data
# import os
# DATABASE_CONFIG = {
#     'host': os.getenv('DB_HOST', 'localhost'),
#     'port': int(os.getenv('DB_PORT', 3306)),
#     'user': os.getenv('DB_USER', 'greenhouse'),
#     'password': os.getenv('DB_PASSWORD', 'greenhouse_password'),
#     'database': os.getenv('DB_NAME', 'smart_greenhouse'),
# }

# ============================================================
# FIREBASE CONFIGURATION
# ============================================================

FIREBASE_CONFIG = {
    'url': 'https://your-project-id.firebaseio.com',  # Replace with your Firebase URL
    'timeout': 10,           # Request timeout in seconds
    'enabled': True,         # Set to False to disable cloud sync
}

# Firebase Data Paths
FIREBASE_PATHS = {
    'sensor_data': '/greenhouse/sensors',
    'actuator_status': '/greenhouse/actuators',
    'system_status': '/greenhouse/status',
    'alerts': '/greenhouse/alerts',
}

# ============================================================
# LOGGING CONFIGURATION
# ============================================================

LOG_CONFIG = {
    'level': 'INFO',         # DEBUG, INFO, WARNING, ERROR, CRITICAL
    'format': '%(asctime)s - %(levelname)s - %(message)s',
    'date_format': '%Y-%m-%d %H:%M:%S',
    'file': '/var/log/greenhouse/greenhouse.log',  # Log file path
    'max_size': 10 * 1024 * 1024,  # 10 MB max log file size
    'backup_count': 5,       # Number of backup log files to keep
    'console_output': True,  # Also print to console
}

# ============================================================
# SYSTEM CONFIGURATION
# ============================================================

SYSTEM_CONFIG = {
    'name': 'Smart Greenhouse System',
    'version': '1.0.0',
    'location': 'Greenhouse-01',  # Identifier for multi-greenhouse setups
    'timezone': 'Asia/Manila',    # Local timezone
    'debug_mode': False,          # Enable debug mode for testing
}

# ============================================================
# ALERT CONFIGURATION
# ============================================================

ALERT_CONFIG = {
    'enabled': True,
    'critical_temp_high': 40.0,   # Send alert if temp exceeds this
    'critical_temp_low': 5.0,     # Send alert if temp drops below this
    'critical_moisture_low': 15.0, # Send alert if moisture drops below this
    'sensor_failure_timeout': 60,  # Alert if no readings for this many seconds
}

# ============================================================
# ACTUATOR NAMES (for logging and display)
# ============================================================

ACTUATOR_NAMES = {
    'pump': 'Water Pump',
    'fan': 'Ventilation Fan',
    'light': 'Grow Light'
}

# ============================================================
# GPIO PIN SUMMARY (for reference)
# ============================================================
"""
GPIO PIN MAPPING REFERENCE:
===========================
Physical Pin | BCM GPIO | Function           | Component
---------------------------------------------------------
     1       |   3.3V   | Power              | DHT22, MCP3008
     2       |   5V     | Power              | Relays
     6       |   GND    | Ground             | DHT22
     7       |   GPIO4  | Digital Input      | DHT22 DATA
     9       |   GND    | Ground             | Relays
    11       |  GPIO17  | Digital Output     | Relay - Pump
    13       |  GPIO27  | Digital Output     | Relay - Fan
    15       |  GPIO22  | Digital Output     | Relay - Light
    19       |  GPIO10  | SPI MOSI           | MCP3008 DIN
    20       |   GND    | Ground             | MCP3008
    21       |   GPIO9  | SPI MISO           | MCP3008 DOUT
    23       |  GPIO11  | SPI CLK            | MCP3008 CLK
    24       |   GPIO8  | SPI CE0            | MCP3008 CS
"""

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_relay_state(active: bool) -> bool:
    """
    Convert logical state to physical relay state.
    Accounts for active-low relay modules.
    
    Args:
        active: True if actuator should be ON
        
    Returns:
        GPIO output value (True/False)
    """
    if RELAY_ACTIVE_LOW:
        return not active  # Invert for active-low relays
    return active


def adc_to_soil_moisture(adc_value: int) -> float:
    """
    Convert ADC reading to soil moisture percentage.
    
    Args:
        adc_value: Raw ADC value (0-1023)
        
    Returns:
        Soil moisture percentage (0-100)
    """
    # Linear interpolation
    moisture = 100.0 * (SOIL_DRY_VALUE - adc_value) / (SOIL_DRY_VALUE - SOIL_WET_VALUE)
    # Clamp to valid range
    return max(0.0, min(100.0, moisture))


def adc_to_light_level(adc_value: int) -> int:
    """
    Convert ADC reading to approximate light level in lux.
    
    Args:
        adc_value: Raw ADC value (0-1023)
        
    Returns:
        Approximate light level in lux
    """
    # Inverse relationship: higher ADC = darker
    if adc_value >= LDR_DARK_VALUE:
        return 0
    if adc_value <= LDR_BRIGHT_VALUE:
        return LDR_REFERENCE_LUX
    
    # Logarithmic approximation for LDR response
    ratio = (LDR_DARK_VALUE - adc_value) / (LDR_DARK_VALUE - LDR_BRIGHT_VALUE)
    lux = int(LDR_REFERENCE_LUX * ratio)
    return max(0, lux)


# ============================================================
# VALIDATION
# ============================================================

def validate_config():
    """Validate configuration values on startup."""
    errors = []
    
    # Check GPIO pins are unique
    pins = [DHT_SENSOR_PIN, RELAY_PUMP_PIN, RELAY_FAN_PIN, RELAY_LIGHT_PIN]
    if len(pins) != len(set(pins)):
        errors.append("GPIO pins must be unique!")
    
    # Check threshold logic
    if SOIL_MOISTURE_LOW >= SOIL_MOISTURE_HIGH:
        errors.append("SOIL_MOISTURE_LOW must be less than SOIL_MOISTURE_HIGH")
    
    if TEMPERATURE_LOW >= TEMPERATURE_HIGH:
        errors.append("TEMPERATURE_LOW must be less than TEMPERATURE_HIGH")
    
    if LIGHT_LEVEL_LOW >= LIGHT_LEVEL_HIGH:
        errors.append("LIGHT_LEVEL_LOW must be less than LIGHT_LEVEL_HIGH")
    
    if SAMPLE_INTERVAL < 1:
        errors.append("SAMPLE_INTERVAL must be at least 1 second")
    
    if errors:
        raise ValueError("Configuration errors:\n" + "\n".join(errors))
    
    return True


# Run validation when module is imported
if __name__ != "__main__":
    try:
        validate_config()
    except ValueError as e:
        print(f"WARNING: {e}")

