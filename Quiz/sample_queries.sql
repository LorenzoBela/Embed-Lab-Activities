-- ============================================================
-- SMART GREENHOUSE SYSTEM - SAMPLE SQL QUERIES
-- Database: MariaDB / MySQL
-- ============================================================

USE smart_greenhouse;

-- ============================================================
-- SECTION 1: INSERT QUERIES - Adding Data
-- ============================================================

-- 1.1 Insert a new sensor reading manually
INSERT INTO sensor_readings (temperature, humidity, soil_moisture, light_level)
VALUES (25.50, 65.30, 45.00, 450);

-- 1.2 Insert multiple sensor readings at once
INSERT INTO sensor_readings (temperature, humidity, soil_moisture, light_level) VALUES
    (26.20, 62.10, 42.50, 380),
    (27.80, 58.40, 38.00, 520),
    (24.50, 70.20, 55.00, 280),
    (29.10, 55.00, 28.50, 650);

-- 1.3 Insert using stored procedure (recommended)
CALL add_sensor_reading(26.75, 63.50, 40.00, 420);

-- 1.4 Log an actuator action manually
INSERT INTO actuator_logs (actuator_type, action, triggered_by, trigger_value, reading_id)
VALUES ('pump', 'ON', 'soil_moisture', 28.50, 5);

-- 1.5 Log actuator using stored procedure
CALL log_actuator_action('fan', 'ON', 'temperature', 31.50, 3);

-- 1.6 Insert a system log entry
INSERT INTO system_logs (log_level, message, component)
VALUES ('INFO', 'System started successfully', 'main');


-- ============================================================
-- SECTION 2: SELECT QUERIES - Retrieving Data
-- ============================================================

-- 2.1 Get all sensor readings
SELECT * FROM sensor_readings ORDER BY timestamp DESC;

-- 2.2 Get the latest 10 sensor readings
SELECT * FROM sensor_readings 
ORDER BY timestamp DESC 
LIMIT 10;

-- 2.3 Get readings from the last hour
SELECT * FROM sensor_readings 
WHERE timestamp >= DATE_SUB(NOW(), INTERVAL 1 HOUR)
ORDER BY timestamp DESC;

-- 2.4 Get readings from today
SELECT * FROM sensor_readings 
WHERE DATE(timestamp) = CURDATE()
ORDER BY timestamp ASC;

-- 2.5 Get specific sensor values only
SELECT 
    id,
    temperature,
    humidity,
    timestamp
FROM sensor_readings
ORDER BY timestamp DESC
LIMIT 20;

-- 2.6 Get readings with temperature above threshold
SELECT * FROM sensor_readings 
WHERE temperature > 30
ORDER BY timestamp DESC;

-- 2.7 Get readings where soil moisture is low (needs watering)
SELECT * FROM sensor_readings 
WHERE soil_moisture < 30
ORDER BY timestamp DESC;

-- 2.8 Get readings in a date range
SELECT * FROM sensor_readings 
WHERE timestamp BETWEEN '2025-01-01 00:00:00' AND '2025-12-31 23:59:59'
ORDER BY timestamp ASC;

-- 2.9 Get average values for each hour today
SELECT 
    HOUR(timestamp) as hour,
    ROUND(AVG(temperature), 2) as avg_temp,
    ROUND(AVG(humidity), 2) as avg_humidity,
    ROUND(AVG(soil_moisture), 2) as avg_moisture,
    ROUND(AVG(light_level), 0) as avg_light,
    COUNT(*) as readings_count
FROM sensor_readings
WHERE DATE(timestamp) = CURDATE()
GROUP BY HOUR(timestamp)
ORDER BY hour;


-- ============================================================
-- SECTION 3: ACTUATOR QUERIES
-- ============================================================

-- 3.1 Get all actuator logs
SELECT * FROM actuator_logs ORDER BY timestamp DESC;

-- 3.2 Get pump activity history
SELECT * FROM actuator_logs 
WHERE actuator_type = 'pump'
ORDER BY timestamp DESC
LIMIT 20;

-- 3.3 Get current status of all actuators (using view)
SELECT * FROM actuator_status;

-- 3.4 Count actuator activations today
SELECT 
    actuator_type,
    action,
    COUNT(*) as count
FROM actuator_logs
WHERE DATE(timestamp) = CURDATE()
GROUP BY actuator_type, action
ORDER BY actuator_type, action;

-- 3.5 Get actuator activity with associated sensor readings
SELECT 
    al.id,
    al.actuator_type,
    al.action,
    al.triggered_by,
    al.trigger_value,
    al.timestamp as action_time,
    sr.temperature,
    sr.humidity,
    sr.soil_moisture,
    sr.light_level
FROM actuator_logs al
LEFT JOIN sensor_readings sr ON al.reading_id = sr.id
ORDER BY al.timestamp DESC
LIMIT 20;


-- ============================================================
-- SECTION 4: THRESHOLD QUERIES
-- ============================================================

-- 4.1 View all threshold settings
SELECT * FROM thresholds;

-- 4.2 Get threshold for specific actuator
SELECT * FROM thresholds 
WHERE actuator_type = 'pump';

-- 4.3 Update a threshold value
UPDATE thresholds 
SET min_value = 25.00 
WHERE parameter_name = 'soil_moisture';

-- 4.4 Get thresholds with descriptions
SELECT 
    parameter_name,
    min_value,
    max_value,
    actuator_type,
    description,
    updated_at
FROM thresholds
ORDER BY actuator_type;


-- ============================================================
-- SECTION 5: SYNC QUEUE QUERIES
-- ============================================================

-- 5.1 View all pending sync items
SELECT * FROM pending_sync;

-- 5.2 Get count of pending syncs by status
SELECT 
    sync_status,
    COUNT(*) as count
FROM sync_queue
GROUP BY sync_status;

-- 5.3 Get failed syncs that need retry
SELECT * FROM sync_queue 
WHERE sync_status = 'failed' 
AND retry_count < 3
ORDER BY created_at ASC;

-- 5.4 Mark a reading as synced
CALL mark_synced(1);

-- 5.5 Update sync queue status manually
UPDATE sync_queue 
SET sync_status = 'success', updated_at = NOW()
WHERE reading_id = 1;


-- ============================================================
-- SECTION 6: AGGREGATION AND STATISTICS
-- ============================================================

-- 6.1 Get daily statistics for today
CALL get_daily_statistics(CURDATE());

-- 6.2 Get daily statistics for a specific date
CALL get_daily_statistics('2025-01-15');

-- 6.3 Get overall statistics
SELECT 
    COUNT(*) as total_readings,
    ROUND(AVG(temperature), 2) as avg_temperature,
    ROUND(MIN(temperature), 2) as min_temperature,
    ROUND(MAX(temperature), 2) as max_temperature,
    ROUND(AVG(humidity), 2) as avg_humidity,
    ROUND(AVG(soil_moisture), 2) as avg_soil_moisture,
    ROUND(AVG(light_level), 0) as avg_light
FROM sensor_readings;

-- 6.4 Get statistics by day for the last week
SELECT 
    DATE(timestamp) as date,
    COUNT(*) as readings,
    ROUND(AVG(temperature), 2) as avg_temp,
    ROUND(AVG(humidity), 2) as avg_humidity,
    ROUND(AVG(soil_moisture), 2) as avg_moisture
FROM sensor_readings
WHERE timestamp >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
GROUP BY DATE(timestamp)
ORDER BY date DESC;

-- 6.5 Find peak temperature times
SELECT 
    HOUR(timestamp) as hour,
    ROUND(MAX(temperature), 2) as max_temp,
    ROUND(AVG(temperature), 2) as avg_temp
FROM sensor_readings
WHERE DATE(timestamp) = CURDATE()
GROUP BY HOUR(timestamp)
ORDER BY max_temp DESC
LIMIT 5;

-- 6.6 Calculate how long pump was active today
SELECT 
    actuator_type,
    COUNT(*) as activation_count,
    SUM(CASE WHEN action = 'ON' THEN 1 ELSE 0 END) as times_turned_on,
    SUM(CASE WHEN action = 'OFF' THEN 1 ELSE 0 END) as times_turned_off
FROM actuator_logs
WHERE DATE(timestamp) = CURDATE()
GROUP BY actuator_type;


-- ============================================================
-- SECTION 7: SYSTEM LOGS QUERIES
-- ============================================================

-- 7.1 Get recent system logs
SELECT * FROM system_logs 
ORDER BY timestamp DESC 
LIMIT 50;

-- 7.2 Get error logs only
SELECT * FROM system_logs 
WHERE log_level IN ('ERROR', 'CRITICAL')
ORDER BY timestamp DESC;

-- 7.3 Get logs by component
SELECT * FROM system_logs 
WHERE component = 'sensor_reader'
ORDER BY timestamp DESC
LIMIT 20;

-- 7.4 Count logs by level
SELECT 
    log_level,
    COUNT(*) as count
FROM system_logs
WHERE DATE(timestamp) = CURDATE()
GROUP BY log_level;


-- ============================================================
-- SECTION 8: ADVANCED QUERIES
-- ============================================================

-- 8.1 Find readings that triggered actuator actions
SELECT 
    sr.*,
    al.actuator_type,
    al.action
FROM sensor_readings sr
INNER JOIN actuator_logs al ON sr.id = al.reading_id
ORDER BY sr.timestamp DESC;

-- 8.2 Get readings that haven't been synced
SELECT * FROM sensor_readings 
WHERE synced = FALSE
ORDER BY timestamp ASC;

-- 8.3 Identify problematic periods (high temp + low moisture)
SELECT 
    timestamp,
    temperature,
    soil_moisture,
    'CRITICAL' as status
FROM sensor_readings
WHERE temperature > 30 AND soil_moisture < 30
ORDER BY timestamp DESC;

-- 8.4 Calculate sync success rate
SELECT 
    ROUND(
        (SELECT COUNT(*) FROM sync_queue WHERE sync_status = 'success') * 100.0 /
        NULLIF((SELECT COUNT(*) FROM sync_queue), 0),
        2
    ) as sync_success_rate_percent;

-- 8.5 Get hourly pattern analysis
SELECT 
    HOUR(timestamp) as hour_of_day,
    ROUND(AVG(temperature), 2) as avg_temp,
    ROUND(AVG(humidity), 2) as avg_humidity,
    ROUND(AVG(light_level), 0) as avg_light,
    COUNT(*) as sample_count
FROM sensor_readings
GROUP BY HOUR(timestamp)
ORDER BY hour_of_day;

-- 8.6 Find consecutive readings where conditions were bad
SELECT 
    id,
    temperature,
    soil_moisture,
    timestamp,
    TIMESTAMPDIFF(MINUTE, 
        LAG(timestamp) OVER (ORDER BY timestamp), 
        timestamp
    ) as minutes_since_last
FROM sensor_readings
WHERE temperature > 28 OR soil_moisture < 35
ORDER BY timestamp DESC
LIMIT 20;


-- ============================================================
-- SECTION 9: MAINTENANCE QUERIES
-- ============================================================

-- 9.1 Count records in each table
SELECT 'sensor_readings' as table_name, COUNT(*) as record_count FROM sensor_readings
UNION ALL
SELECT 'actuator_logs', COUNT(*) FROM actuator_logs
UNION ALL
SELECT 'sync_queue', COUNT(*) FROM sync_queue
UNION ALL
SELECT 'system_logs', COUNT(*) FROM system_logs
UNION ALL
SELECT 'thresholds', COUNT(*) FROM thresholds;

-- 9.2 Check table sizes
SELECT 
    table_name,
    ROUND(data_length / 1024 / 1024, 2) as data_size_mb,
    ROUND(index_length / 1024 / 1024, 2) as index_size_mb,
    table_rows
FROM information_schema.tables
WHERE table_schema = 'smart_greenhouse';

-- 9.3 Delete old unsynced readings (cleanup)
-- DELETE FROM sensor_readings 
-- WHERE synced = FALSE 
-- AND timestamp < DATE_SUB(NOW(), INTERVAL 7 DAY);

-- 9.4 Reset sync queue for failed items
UPDATE sync_queue 
SET sync_status = 'pending', retry_count = 0
WHERE sync_status = 'failed';

-- 9.5 Optimize tables (run periodically)
-- OPTIMIZE TABLE sensor_readings;
-- OPTIMIZE TABLE actuator_logs;
-- OPTIMIZE TABLE sync_queue;

