-- ============================================================
-- SMART GREENHOUSE SYSTEM - DATABASE SCHEMA
-- Database: MariaDB / MySQL
-- ============================================================

-- Create the database
CREATE DATABASE IF NOT EXISTS smart_greenhouse
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE smart_greenhouse;

-- ============================================================
-- TABLE: sensor_readings
-- Description: Stores all environmental sensor data readings
-- ============================================================
CREATE TABLE IF NOT EXISTS sensor_readings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    temperature DECIMAL(5,2) NOT NULL COMMENT 'Temperature in Celsius',
    humidity DECIMAL(5,2) NOT NULL COMMENT 'Relative humidity percentage',
    soil_moisture DECIMAL(5,2) NOT NULL COMMENT 'Soil moisture percentage (0-100)',
    light_level INT NOT NULL COMMENT 'Light intensity in lux',
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT 'Reading timestamp',
    synced BOOLEAN DEFAULT FALSE COMMENT 'Whether synced to Firebase',
    
    INDEX idx_timestamp (timestamp),
    INDEX idx_synced (synced),
    INDEX idx_sync_status (synced, timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- TABLE: actuator_logs
-- Description: Logs all actuator state changes and actions
-- ============================================================
CREATE TABLE IF NOT EXISTS actuator_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    actuator_type ENUM('pump', 'fan', 'light') NOT NULL COMMENT 'Type of actuator',
    action ENUM('ON', 'OFF') NOT NULL COMMENT 'Action performed',
    triggered_by VARCHAR(50) NOT NULL COMMENT 'What triggered the action (e.g., soil_moisture, temperature)',
    trigger_value DECIMAL(10,2) COMMENT 'The sensor value that triggered the action',
    reading_id INT COMMENT 'Reference to the sensor reading that triggered this',
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT 'Action timestamp',
    synced BOOLEAN DEFAULT FALSE COMMENT 'Whether synced to Firebase',
    
    INDEX idx_actuator_type (actuator_type),
    INDEX idx_timestamp (timestamp),
    INDEX idx_synced (synced),
    
    FOREIGN KEY (reading_id) REFERENCES sensor_readings(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- TABLE: thresholds
-- Description: Stores configurable threshold values for automation
-- ============================================================
CREATE TABLE IF NOT EXISTS thresholds (
    id INT AUTO_INCREMENT PRIMARY KEY,
    parameter_name VARCHAR(50) NOT NULL UNIQUE COMMENT 'Name of the parameter (e.g., soil_moisture_low)',
    min_value DECIMAL(10,2) COMMENT 'Minimum threshold value',
    max_value DECIMAL(10,2) COMMENT 'Maximum threshold value',
    actuator_type ENUM('pump', 'fan', 'light') NOT NULL COMMENT 'Associated actuator',
    description VARCHAR(255) COMMENT 'Human-readable description',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_parameter (parameter_name),
    INDEX idx_actuator (actuator_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- TABLE: sync_queue
-- Description: Queue for offline-first cloud synchronization
-- ============================================================
CREATE TABLE IF NOT EXISTS sync_queue (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reading_id INT NOT NULL COMMENT 'Reference to sensor reading to sync',
    sync_status ENUM('pending', 'in_progress', 'success', 'failed') DEFAULT 'pending',
    retry_count INT DEFAULT 0 COMMENT 'Number of sync attempts',
    last_error TEXT COMMENT 'Last error message if sync failed',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_status (sync_status),
    INDEX idx_created (created_at),
    INDEX idx_pending (sync_status, retry_count),
    
    FOREIGN KEY (reading_id) REFERENCES sensor_readings(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- TABLE: system_logs
-- Description: General system event logging
-- ============================================================
CREATE TABLE IF NOT EXISTS system_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    log_level ENUM('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL') NOT NULL,
    message TEXT NOT NULL,
    component VARCHAR(50) COMMENT 'System component that generated the log',
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_level (log_level),
    INDEX idx_timestamp (timestamp),
    INDEX idx_component (component)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- INSERT DEFAULT THRESHOLD VALUES
-- ============================================================
INSERT INTO thresholds (parameter_name, min_value, max_value, actuator_type, description) VALUES
    ('soil_moisture', 30.00, NULL, 'pump', 'Turn ON pump when soil moisture drops below 30%'),
    ('temperature_high', NULL, 30.00, 'fan', 'Turn ON fan when temperature exceeds 30°C'),
    ('temperature_low', 18.00, NULL, 'fan', 'Turn OFF fan when temperature drops below 18°C'),
    ('light_low', 200.00, NULL, 'light', 'Turn ON grow light when light level drops below 200 lux'),
    ('light_high', NULL, 600.00, 'light', 'Turn OFF grow light when light level exceeds 600 lux');

-- ============================================================
-- CREATE VIEW: latest_readings
-- Description: View for easily accessing the most recent readings
-- ============================================================
CREATE OR REPLACE VIEW latest_readings AS
SELECT 
    id,
    temperature,
    humidity,
    soil_moisture,
    light_level,
    timestamp,
    synced
FROM sensor_readings
ORDER BY timestamp DESC
LIMIT 100;

-- ============================================================
-- CREATE VIEW: actuator_status
-- Description: Shows the latest status of each actuator
-- ============================================================
CREATE OR REPLACE VIEW actuator_status AS
SELECT 
    actuator_type,
    action as current_status,
    timestamp as last_changed,
    triggered_by,
    trigger_value
FROM actuator_logs al1
WHERE timestamp = (
    SELECT MAX(timestamp) 
    FROM actuator_logs al2 
    WHERE al2.actuator_type = al1.actuator_type
);

-- ============================================================
-- CREATE VIEW: pending_sync
-- Description: Shows all readings pending cloud sync
-- ============================================================
CREATE OR REPLACE VIEW pending_sync AS
SELECT 
    sq.id as queue_id,
    sq.reading_id,
    sr.temperature,
    sr.humidity,
    sr.soil_moisture,
    sr.light_level,
    sr.timestamp as reading_time,
    sq.sync_status,
    sq.retry_count,
    sq.last_error,
    sq.created_at as queued_at
FROM sync_queue sq
JOIN sensor_readings sr ON sq.reading_id = sr.id
WHERE sq.sync_status IN ('pending', 'failed')
ORDER BY sq.created_at ASC;

-- ============================================================
-- STORED PROCEDURE: add_sensor_reading
-- Description: Adds a new sensor reading and queues it for sync
-- ============================================================
DELIMITER //

CREATE PROCEDURE add_sensor_reading(
    IN p_temperature DECIMAL(5,2),
    IN p_humidity DECIMAL(5,2),
    IN p_soil_moisture DECIMAL(5,2),
    IN p_light_level INT
)
BEGIN
    DECLARE new_reading_id INT;
    
    -- Insert the sensor reading
    INSERT INTO sensor_readings (temperature, humidity, soil_moisture, light_level)
    VALUES (p_temperature, p_humidity, p_soil_moisture, p_light_level);
    
    SET new_reading_id = LAST_INSERT_ID();
    
    -- Add to sync queue
    INSERT INTO sync_queue (reading_id, sync_status)
    VALUES (new_reading_id, 'pending');
    
    -- Return the new reading ID
    SELECT new_reading_id as reading_id;
END //

DELIMITER ;

-- ============================================================
-- STORED PROCEDURE: log_actuator_action
-- Description: Logs an actuator state change
-- ============================================================
DELIMITER //

CREATE PROCEDURE log_actuator_action(
    IN p_actuator_type ENUM('pump', 'fan', 'light'),
    IN p_action ENUM('ON', 'OFF'),
    IN p_triggered_by VARCHAR(50),
    IN p_trigger_value DECIMAL(10,2),
    IN p_reading_id INT
)
BEGIN
    INSERT INTO actuator_logs (actuator_type, action, triggered_by, trigger_value, reading_id)
    VALUES (p_actuator_type, p_action, p_triggered_by, p_trigger_value, p_reading_id);
END //

DELIMITER ;

-- ============================================================
-- STORED PROCEDURE: mark_synced
-- Description: Marks readings as synced after successful cloud upload
-- ============================================================
DELIMITER //

CREATE PROCEDURE mark_synced(
    IN p_reading_id INT
)
BEGIN
    -- Update sensor reading sync status
    UPDATE sensor_readings 
    SET synced = TRUE 
    WHERE id = p_reading_id;
    
    -- Update sync queue status
    UPDATE sync_queue 
    SET sync_status = 'success', updated_at = CURRENT_TIMESTAMP
    WHERE reading_id = p_reading_id;
    
    -- Also mark related actuator logs as synced
    UPDATE actuator_logs 
    SET synced = TRUE 
    WHERE reading_id = p_reading_id;
END //

DELIMITER ;

-- ============================================================
-- STORED PROCEDURE: get_daily_statistics
-- Description: Returns daily statistics for sensor readings
-- ============================================================
DELIMITER //

CREATE PROCEDURE get_daily_statistics(
    IN p_date DATE
)
BEGIN
    SELECT 
        DATE(timestamp) as date,
        COUNT(*) as total_readings,
        ROUND(AVG(temperature), 2) as avg_temperature,
        ROUND(MIN(temperature), 2) as min_temperature,
        ROUND(MAX(temperature), 2) as max_temperature,
        ROUND(AVG(humidity), 2) as avg_humidity,
        ROUND(AVG(soil_moisture), 2) as avg_soil_moisture,
        ROUND(AVG(light_level), 0) as avg_light_level
    FROM sensor_readings
    WHERE DATE(timestamp) = COALESCE(p_date, CURDATE())
    GROUP BY DATE(timestamp);
END //

DELIMITER ;

-- ============================================================
-- EVENT: cleanup_old_readings
-- Description: Automatically removes readings older than 30 days
-- (Enable event scheduler: SET GLOBAL event_scheduler = ON)
-- ============================================================
CREATE EVENT IF NOT EXISTS cleanup_old_readings
ON SCHEDULE EVERY 1 DAY
STARTS CURRENT_TIMESTAMP
DO
BEGIN
    -- Delete old sync queue entries first (due to foreign key)
    DELETE FROM sync_queue 
    WHERE reading_id IN (
        SELECT id FROM sensor_readings 
        WHERE timestamp < DATE_SUB(NOW(), INTERVAL 30 DAY)
        AND synced = TRUE
    );
    
    -- Delete old sensor readings
    DELETE FROM sensor_readings 
    WHERE timestamp < DATE_SUB(NOW(), INTERVAL 30 DAY)
    AND synced = TRUE;
    
    -- Delete old actuator logs
    DELETE FROM actuator_logs 
    WHERE timestamp < DATE_SUB(NOW(), INTERVAL 30 DAY)
    AND synced = TRUE;
    
    -- Delete old system logs
    DELETE FROM system_logs 
    WHERE timestamp < DATE_SUB(NOW(), INTERVAL 7 DAY);
END;

-- ============================================================
-- GRANT PERMISSIONS (adjust user as needed)
-- ============================================================
-- CREATE USER IF NOT EXISTS 'greenhouse'@'localhost' IDENTIFIED BY 'greenhouse_password';
-- GRANT ALL PRIVILEGES ON smart_greenhouse.* TO 'greenhouse'@'localhost';
-- FLUSH PRIVILEGES;

-- ============================================================
-- VERIFY INSTALLATION
-- ============================================================
SELECT 'Database schema created successfully!' as status;
SHOW TABLES;

