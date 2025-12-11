#!/usr/bin/env python3
"""
============================================================
SMART GREENHOUSE MONITORING AND CONTROL SYSTEM
============================================================

A Raspberry Pi-based embedded system for automated greenhouse
environmental monitoring and control.

Features:
- Environmental sensor reading (DHT22, soil moisture, light)
- Automatic actuator control (pump, fan, grow light)
- Local MariaDB database storage
- Firebase cloud synchronization with offline support
- Configurable thresholds and hysteresis

Hardware Requirements:
- Raspberry Pi 5 (or Pi 4)
- DHT22 Temperature/Humidity Sensor
- Soil Moisture Sensor (Analog)
- LDR Light Sensor
- MCP3008 ADC (for analog sensors)
- 3x Relay Modules (for actuators)
- Water Pump, Ventilation Fan, Grow Light

Author: Smart Greenhouse Project
Version: 1.0.0
============================================================
"""

import time
import logging
import threading
from datetime import datetime
from typing import Optional, Dict, Any, Tuple

# Raspberry Pi GPIO Library
try:
    import RPi.GPIO as GPIO
    RPI_AVAILABLE = True
except ImportError:
    print("WARNING: RPi.GPIO not available. Running in simulation mode.")
    RPI_AVAILABLE = False

# DHT Sensor Library
try:
    import Adafruit_DHT
    DHT_AVAILABLE = True
except ImportError:
    print("WARNING: Adafruit_DHT not available. DHT sensor will be simulated.")
    DHT_AVAILABLE = False

# SPI Library for MCP3008
try:
    import spidev
    SPI_AVAILABLE = True
except ImportError:
    print("WARNING: spidev not available. ADC will be simulated.")
    SPI_AVAILABLE = False

# Database Library
try:
    import mysql.connector
    from mysql.connector import pooling
    DB_AVAILABLE = True
except ImportError:
    print("WARNING: mysql.connector not available. Database operations disabled.")
    DB_AVAILABLE = False

# HTTP Library for Firebase
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    print("WARNING: requests not available. Cloud sync disabled.")
    REQUESTS_AVAILABLE = False

# Import configuration
from config import (
    # GPIO Pins
    DHT_SENSOR_PIN, DHT_SENSOR_TYPE,
    MCP3008_CLK, MCP3008_MISO, MCP3008_MOSI, MCP3008_CS,
    SOIL_MOISTURE_CHANNEL, LIGHT_SENSOR_CHANNEL,
    RELAY_PUMP_PIN, RELAY_FAN_PIN, RELAY_LIGHT_PIN,
    # Thresholds
    SOIL_MOISTURE_LOW, SOIL_MOISTURE_HIGH,
    TEMPERATURE_HIGH, TEMPERATURE_LOW,
    LIGHT_LEVEL_LOW, LIGHT_LEVEL_HIGH,
    # Timing
    SAMPLE_INTERVAL, ACTUATOR_MIN_INTERVAL,
    SYNC_INTERVAL, SYNC_MAX_RETRIES,
    # Configuration
    DATABASE_CONFIG, FIREBASE_CONFIG, LOG_CONFIG, SYSTEM_CONFIG,
    ACTUATOR_NAMES,
    # Helper functions
    get_relay_state, adc_to_soil_moisture, adc_to_light_level
)


# ============================================================
# LOGGING SETUP
# ============================================================

def setup_logging():
    """Configure logging for the application."""
    log_format = LOG_CONFIG.get('format', '%(asctime)s - %(levelname)s - %(message)s')
    log_level = getattr(logging, LOG_CONFIG.get('level', 'INFO'))
    
    # Create logger
    logger = logging.getLogger('greenhouse')
    logger.setLevel(log_level)
    
    # Console handler
    if LOG_CONFIG.get('console_output', True):
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(log_format))
        logger.addHandler(console_handler)
    
    # File handler (optional)
    log_file = LOG_CONFIG.get('file')
    if log_file:
        try:
            from logging.handlers import RotatingFileHandler
            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=LOG_CONFIG.get('max_size', 10*1024*1024),
                backupCount=LOG_CONFIG.get('backup_count', 5)
            )
            file_handler.setFormatter(logging.Formatter(log_format))
            logger.addHandler(file_handler)
        except Exception as e:
            logger.warning(f"Could not setup file logging: {e}")
    
    return logger


logger = setup_logging()


# ============================================================
# SENSOR READING CLASS
# ============================================================

class SensorReading:
    """Data class for sensor readings."""
    
    def __init__(self, temperature: float, humidity: float,
                 soil_moisture: float, light_level: int,
                 timestamp: datetime = None):
        self.temperature = temperature
        self.humidity = humidity
        self.soil_moisture = soil_moisture
        self.light_level = light_level
        self.timestamp = timestamp or datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database/API."""
        return {
            'temperature': round(self.temperature, 2),
            'humidity': round(self.humidity, 2),
            'soil_moisture': round(self.soil_moisture, 2),
            'light_level': self.light_level,
            'timestamp': self.timestamp.isoformat()
        }
    
    def is_valid(self) -> bool:
        """Check if readings are within valid ranges."""
        if self.temperature < -40 or self.temperature > 80:
            return False
        if self.humidity < 0 or self.humidity > 100:
            return False
        if self.soil_moisture < 0 or self.soil_moisture > 100:
            return False
        if self.light_level < 0 or self.light_level > 100000:
            return False
        return True
    
    def __str__(self):
        return (f"Temp: {self.temperature:.1f}°C | "
                f"Humidity: {self.humidity:.1f}% | "
                f"Soil: {self.soil_moisture:.1f}% | "
                f"Light: {self.light_level} lux")


# ============================================================
# ACTUATOR STATE CLASS
# ============================================================

class ActuatorState:
    """Manages actuator states with hysteresis."""
    
    def __init__(self):
        self.pump_on = False
        self.fan_on = False
        self.light_on = False
        self.last_pump_change = 0
        self.last_fan_change = 0
        self.last_light_change = 0
    
    def can_change(self, actuator: str) -> bool:
        """Check if enough time has passed since last state change."""
        now = time.time()
        last_change = getattr(self, f'last_{actuator}_change', 0)
        return (now - last_change) >= ACTUATOR_MIN_INTERVAL
    
    def set_state(self, actuator: str, state: bool):
        """Update actuator state and timestamp."""
        setattr(self, f'{actuator}_on', state)
        setattr(self, f'last_{actuator}_change', time.time())


# ============================================================
# GPIO CONTROLLER CLASS
# ============================================================

class GPIOController:
    """Handles all GPIO operations."""
    
    def __init__(self):
        self.initialized = False
        self.spi = None
    
    def setup(self):
        """Initialize GPIO pins and SPI."""
        if not RPI_AVAILABLE:
            logger.warning("GPIO not available - running in simulation mode")
            self.initialized = True
            return
        
        try:
            # Set GPIO mode
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            
            # Setup relay output pins
            GPIO.setup(RELAY_PUMP_PIN, GPIO.OUT)
            GPIO.setup(RELAY_FAN_PIN, GPIO.OUT)
            GPIO.setup(RELAY_LIGHT_PIN, GPIO.OUT)
            
            # Initialize relays to OFF state
            GPIO.output(RELAY_PUMP_PIN, get_relay_state(False))
            GPIO.output(RELAY_FAN_PIN, get_relay_state(False))
            GPIO.output(RELAY_LIGHT_PIN, get_relay_state(False))
            
            # Setup SPI for MCP3008
            if SPI_AVAILABLE:
                self.spi = spidev.SpiDev()
                self.spi.open(0, 0)  # Bus 0, Device 0
                self.spi.max_speed_hz = 1350000
            
            self.initialized = True
            logger.info("GPIO initialized successfully")
            
        except Exception as e:
            logger.error(f"GPIO initialization failed: {e}")
            raise
    
    def read_dht22(self) -> Tuple[Optional[float], Optional[float]]:
        """Read temperature and humidity from DHT22."""
        if not DHT_AVAILABLE or not RPI_AVAILABLE:
            # Simulation mode
            import random
            return (
                25.0 + random.uniform(-5, 10),
                60.0 + random.uniform(-20, 20)
            )
        
        try:
            humidity, temperature = Adafruit_DHT.read_retry(
                DHT_SENSOR_TYPE, DHT_SENSOR_PIN, retries=3, delay_seconds=0.5
            )
            return temperature, humidity
        except Exception as e:
            logger.error(f"DHT22 read error: {e}")
            return None, None
    
    def read_adc(self, channel: int) -> int:
        """Read value from MCP3008 ADC channel."""
        if not SPI_AVAILABLE or self.spi is None:
            # Simulation mode
            import random
            return random.randint(200, 800)
        
        try:
            # MCP3008 SPI protocol
            adc = self.spi.xfer2([1, (8 + channel) << 4, 0])
            value = ((adc[1] & 3) << 8) + adc[2]
            return value
        except Exception as e:
            logger.error(f"ADC read error (channel {channel}): {e}")
            return -1
    
    def read_soil_moisture(self) -> float:
        """Read soil moisture sensor and convert to percentage."""
        adc_value = self.read_adc(SOIL_MOISTURE_CHANNEL)
        if adc_value < 0:
            return -1
        return adc_to_soil_moisture(adc_value)
    
    def read_light_level(self) -> int:
        """Read light sensor and convert to lux."""
        adc_value = self.read_adc(LIGHT_SENSOR_CHANNEL)
        if adc_value < 0:
            return -1
        return adc_to_light_level(adc_value)
    
    def set_relay(self, pin: int, state: bool):
        """Set relay state."""
        if not RPI_AVAILABLE:
            return
        
        try:
            GPIO.output(pin, get_relay_state(state))
        except Exception as e:
            logger.error(f"Relay control error (pin {pin}): {e}")
    
    def set_pump(self, state: bool):
        """Control water pump relay."""
        self.set_relay(RELAY_PUMP_PIN, state)
        logger.info(f"Water Pump {'ON' if state else 'OFF'}")
    
    def set_fan(self, state: bool):
        """Control ventilation fan relay."""
        self.set_relay(RELAY_FAN_PIN, state)
        logger.info(f"Ventilation Fan {'ON' if state else 'OFF'}")
    
    def set_light(self, state: bool):
        """Control grow light relay."""
        self.set_relay(RELAY_LIGHT_PIN, state)
        logger.info(f"Grow Light {'ON' if state else 'OFF'}")
    
    def cleanup(self):
        """Cleanup GPIO resources."""
        if RPI_AVAILABLE:
            # Turn off all relays before cleanup
            GPIO.output(RELAY_PUMP_PIN, get_relay_state(False))
            GPIO.output(RELAY_FAN_PIN, get_relay_state(False))
            GPIO.output(RELAY_LIGHT_PIN, get_relay_state(False))
            GPIO.cleanup()
        
        if self.spi:
            self.spi.close()
        
        logger.info("GPIO cleanup completed")


# ============================================================
# DATABASE MANAGER CLASS
# ============================================================

class DatabaseManager:
    """Handles all database operations."""
    
    def __init__(self):
        self.pool = None
        self.connected = False
    
    def connect(self):
        """Establish database connection pool."""
        if not DB_AVAILABLE:
            logger.warning("Database not available - data will not be persisted")
            return False
        
        try:
            self.pool = mysql.connector.pooling.MySQLConnectionPool(
                pool_name=DATABASE_CONFIG.get('pool_name', 'greenhouse_pool'),
                pool_size=DATABASE_CONFIG.get('pool_size', 5),
                host=DATABASE_CONFIG['host'],
                port=DATABASE_CONFIG['port'],
                user=DATABASE_CONFIG['user'],
                password=DATABASE_CONFIG['password'],
                database=DATABASE_CONFIG['database'],
                charset=DATABASE_CONFIG.get('charset', 'utf8mb4')
            )
            self.connected = True
            logger.info("Database connection pool established")
            return True
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            return False
    
    def get_connection(self):
        """Get a connection from the pool."""
        if not self.pool:
            return None
        return self.pool.get_connection()
    
    def save_reading(self, reading: SensorReading) -> Optional[int]:
        """Save sensor reading to database."""
        if not self.connected:
            return None
        
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Call stored procedure
            cursor.callproc('add_sensor_reading', [
                reading.temperature,
                reading.humidity,
                reading.soil_moisture,
                reading.light_level
            ])
            
            # Get the returned reading_id
            for result in cursor.stored_results():
                row = result.fetchone()
                if row:
                    reading_id = row[0]
                    conn.commit()
                    return reading_id
            
            conn.commit()
            return None
            
        except Exception as e:
            logger.error(f"Failed to save reading: {e}")
            if conn:
                conn.rollback()
            return None
        finally:
            if conn:
                conn.close()
    
    def log_actuator(self, actuator_type: str, action: str,
                     triggered_by: str, trigger_value: float,
                     reading_id: Optional[int] = None):
        """Log actuator state change."""
        if not self.connected:
            return
        
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.callproc('log_actuator_action', [
                actuator_type, action, triggered_by, trigger_value, reading_id
            ])
            
            conn.commit()
            
        except Exception as e:
            logger.error(f"Failed to log actuator: {e}")
            if conn:
                conn.rollback()
        finally:
            if conn:
                conn.close()
    
    def get_pending_sync(self, limit: int = 100) -> list:
        """Get readings pending cloud sync."""
        if not self.connected:
            return []
        
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor(dictionary=True)
            
            query = """
                SELECT sr.id, sr.temperature, sr.humidity, 
                       sr.soil_moisture, sr.light_level, sr.timestamp
                FROM sensor_readings sr
                JOIN sync_queue sq ON sr.id = sq.reading_id
                WHERE sq.sync_status IN ('pending', 'failed')
                AND sq.retry_count < %s
                ORDER BY sr.timestamp ASC
                LIMIT %s
            """
            cursor.execute(query, (SYNC_MAX_RETRIES, limit))
            return cursor.fetchall()
            
        except Exception as e:
            logger.error(f"Failed to get pending sync: {e}")
            return []
        finally:
            if conn:
                conn.close()
    
    def mark_synced(self, reading_id: int):
        """Mark reading as synced."""
        if not self.connected:
            return
        
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.callproc('mark_synced', [reading_id])
            conn.commit()
        except Exception as e:
            logger.error(f"Failed to mark synced: {e}")
            if conn:
                conn.rollback()
        finally:
            if conn:
                conn.close()
    
    def close(self):
        """Close database connections."""
        self.connected = False
        logger.info("Database connections closed")


# ============================================================
# FIREBASE SYNC CLASS
# ============================================================

class FirebaseSync:
    """Handles Firebase cloud synchronization."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.enabled = FIREBASE_CONFIG.get('enabled', True) and REQUESTS_AVAILABLE
        self.base_url = FIREBASE_CONFIG.get('url', '')
        self.timeout = FIREBASE_CONFIG.get('timeout', 10)
    
    def is_online(self) -> bool:
        """Check if Firebase is reachable."""
        if not self.enabled or not self.base_url:
            return False
        
        try:
            response = requests.get(
                f"{self.base_url}/.json",
                timeout=5
            )
            return response.status_code == 200
        except:
            return False
    
    def sync_reading(self, reading_data: Dict) -> bool:
        """Sync a single reading to Firebase."""
        if not self.enabled:
            return False
        
        try:
            url = f"{self.base_url}/greenhouse/sensors.json"
            response = requests.post(
                url,
                json=reading_data,
                timeout=self.timeout
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Firebase sync error: {e}")
            return False
    
    def sync_actuator_status(self, status: Dict) -> bool:
        """Sync actuator status to Firebase."""
        if not self.enabled:
            return False
        
        try:
            url = f"{self.base_url}/greenhouse/actuators.json"
            response = requests.put(
                url,
                json=status,
                timeout=self.timeout
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Firebase actuator sync error: {e}")
            return False
    
    def sync_pending(self):
        """Sync all pending readings to Firebase."""
        if not self.enabled or not self.is_online():
            return
        
        pending = self.db.get_pending_sync()
        synced_count = 0
        
        for record in pending:
            data = {
                'temperature': float(record['temperature']),
                'humidity': float(record['humidity']),
                'soil_moisture': float(record['soil_moisture']),
                'light_level': int(record['light_level']),
                'timestamp': record['timestamp'].isoformat()
            }
            
            if self.sync_reading(data):
                self.db.mark_synced(record['id'])
                synced_count += 1
        
        if synced_count > 0:
            logger.info(f"Synced {synced_count} readings to Firebase")


# ============================================================
# MAIN CONTROLLER CLASS
# ============================================================

class SmartGreenhouse:
    """Main controller for the smart greenhouse system."""
    
    def __init__(self):
        self.gpio = GPIOController()
        self.db = DatabaseManager()
        self.firebase = None
        self.actuators = ActuatorState()
        self.running = False
        self.sync_thread = None
    
    def setup(self):
        """Initialize all system components."""
        logger.info("=" * 60)
        logger.info(f"  {SYSTEM_CONFIG['name']} v{SYSTEM_CONFIG['version']}")
        logger.info("=" * 60)
        
        # Initialize GPIO
        self.gpio.setup()
        
        # Connect to database
        self.db.connect()
        
        # Initialize Firebase sync
        self.firebase = FirebaseSync(self.db)
        
        logger.info("System initialization complete")
    
    def read_sensors(self) -> Optional[SensorReading]:
        """Read all sensors and return a SensorReading object."""
        # Read DHT22 (temperature and humidity)
        temperature, humidity = self.gpio.read_dht22()
        if temperature is None or humidity is None:
            logger.warning("Failed to read DHT22 sensor")
            return None
        
        # Read soil moisture
        soil_moisture = self.gpio.read_soil_moisture()
        if soil_moisture < 0:
            logger.warning("Failed to read soil moisture sensor")
            return None
        
        # Read light level
        light_level = self.gpio.read_light_level()
        if light_level < 0:
            logger.warning("Failed to read light sensor")
            return None
        
        # Create reading object
        reading = SensorReading(
            temperature=temperature,
            humidity=humidity,
            soil_moisture=soil_moisture,
            light_level=light_level
        )
        
        # Validate reading
        if not reading.is_valid():
            logger.warning(f"Invalid sensor reading: {reading}")
            return None
        
        return reading
    
    def apply_decision_logic(self, reading: SensorReading, reading_id: Optional[int] = None):
        """Apply threshold-based decision logic for actuator control."""
        
        # ========== WATER PUMP CONTROL ==========
        # Turn ON if soil moisture is below threshold
        if reading.soil_moisture < SOIL_MOISTURE_LOW:
            if not self.actuators.pump_on and self.actuators.can_change('pump'):
                self.gpio.set_pump(True)
                self.actuators.set_state('pump', True)
                self.db.log_actuator('pump', 'ON', 'soil_moisture',
                                    reading.soil_moisture, reading_id)
        # Turn OFF if soil moisture is above high threshold (hysteresis)
        elif reading.soil_moisture >= SOIL_MOISTURE_HIGH:
            if self.actuators.pump_on and self.actuators.can_change('pump'):
                self.gpio.set_pump(False)
                self.actuators.set_state('pump', False)
                self.db.log_actuator('pump', 'OFF', 'soil_moisture',
                                    reading.soil_moisture, reading_id)
        
        # ========== VENTILATION FAN CONTROL ==========
        # Turn ON if temperature is above high threshold
        if reading.temperature > TEMPERATURE_HIGH:
            if not self.actuators.fan_on and self.actuators.can_change('fan'):
                self.gpio.set_fan(True)
                self.actuators.set_state('fan', True)
                self.db.log_actuator('fan', 'ON', 'temperature',
                                    reading.temperature, reading_id)
        # Turn OFF if temperature is below low threshold
        elif reading.temperature < TEMPERATURE_LOW:
            if self.actuators.fan_on and self.actuators.can_change('fan'):
                self.gpio.set_fan(False)
                self.actuators.set_state('fan', False)
                self.db.log_actuator('fan', 'OFF', 'temperature',
                                    reading.temperature, reading_id)
        
        # ========== GROW LIGHT CONTROL ==========
        # Turn ON if light level is below threshold
        if reading.light_level < LIGHT_LEVEL_LOW:
            if not self.actuators.light_on and self.actuators.can_change('light'):
                self.gpio.set_light(True)
                self.actuators.set_state('light', True)
                self.db.log_actuator('light', 'ON', 'light_level',
                                    reading.light_level, reading_id)
        # Turn OFF if light level is above high threshold
        elif reading.light_level > LIGHT_LEVEL_HIGH:
            if self.actuators.light_on and self.actuators.can_change('light'):
                self.gpio.set_light(False)
                self.actuators.set_state('light', False)
                self.db.log_actuator('light', 'OFF', 'light_level',
                                    reading.light_level, reading_id)
    
    def sync_worker(self):
        """Background thread for cloud synchronization."""
        while self.running:
            try:
                self.firebase.sync_pending()
                
                # Sync current actuator status
                status = {
                    'pump': self.actuators.pump_on,
                    'fan': self.actuators.fan_on,
                    'light': self.actuators.light_on,
                    'last_update': datetime.now().isoformat()
                }
                self.firebase.sync_actuator_status(status)
                
            except Exception as e:
                logger.error(f"Sync worker error: {e}")
            
            # Wait for next sync interval
            for _ in range(SYNC_INTERVAL):
                if not self.running:
                    break
                time.sleep(1)
    
    def run(self):
        """Main control loop."""
        self.running = True
        
        # Start sync thread
        if self.firebase.enabled:
            self.sync_thread = threading.Thread(target=self.sync_worker, daemon=True)
            self.sync_thread.start()
            logger.info("Cloud sync thread started")
        
        logger.info(f"Starting main loop (interval: {SAMPLE_INTERVAL}s)")
        logger.info("-" * 60)
        
        try:
            while self.running:
                loop_start = time.time()
                
                # Read sensors
                reading = self.read_sensors()
                
                if reading:
                    # Display current readings
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    print(f"[{timestamp}] {reading}")
                    
                    # Save to database
                    reading_id = self.db.save_reading(reading)
                    
                    # Apply decision logic
                    self.apply_decision_logic(reading, reading_id)
                    
                    # Display actuator status
                    status = (f"         Actuators: "
                             f"Pump={'ON' if self.actuators.pump_on else 'OFF'} | "
                             f"Fan={'ON' if self.actuators.fan_on else 'OFF'} | "
                             f"Light={'ON' if self.actuators.light_on else 'OFF'}")
                    print(status)
                else:
                    logger.warning("Skipping cycle due to sensor read failure")
                
                # Calculate sleep time to maintain consistent interval
                elapsed = time.time() - loop_start
                sleep_time = max(0, SAMPLE_INTERVAL - elapsed)
                time.sleep(sleep_time)
                
        except KeyboardInterrupt:
            logger.info("Received shutdown signal")
        finally:
            self.shutdown()
    
    def shutdown(self):
        """Gracefully shutdown the system."""
        logger.info("Shutting down system...")
        self.running = False
        
        # Wait for sync thread
        if self.sync_thread and self.sync_thread.is_alive():
            self.sync_thread.join(timeout=5)
        
        # Cleanup resources
        self.gpio.cleanup()
        self.db.close()
        
        logger.info("System shutdown complete")


# ============================================================
# MAIN ENTRY POINT
# ============================================================

def main():
    """Main entry point for the smart greenhouse system."""
    greenhouse = SmartGreenhouse()
    
    try:
        greenhouse.setup()
        greenhouse.run()
    except Exception as e:
        logger.critical(f"Fatal error: {e}")
        raise
    finally:
        greenhouse.shutdown()


if __name__ == "__main__":
    main()

