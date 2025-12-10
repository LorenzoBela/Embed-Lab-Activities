    #include <OneWire.h>
#include <DallasTemperature.h>

// DS18B20 temperature sensor on pin 2
#define ONE_WIRE_BUS 2

// TDS sensor on A0
#define TDS_PIN A0

// Constants for sensor calculations
const float VREF = 5.0;          // Reference voltage (5V)
const int ADC_RES = 1023;        // Arduino ADC resolution (10-bit = 1023)
const float TDS_FACTOR = 0.65;   // TDS Meter V1.0 calibration (ppm/V at 25°C)
const float TEMP_COEFF = 0.02;   // Temperature coefficient for TDS
const int SAMPLES = 10;          // Number of samples for averaging
const float MIN_VOLTAGE = 0.5;   // Minimum voltage to detect connected sensor

OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature sensors(&oneWire);

void setup() {
  Serial.begin(115200);  // Higher baud for RPi 5
  pinMode(TDS_PIN, INPUT);  // Explicitly set as input
  sensors.begin();
  delay(1000);  // Wait for RPi to detect serial port
  Serial.println("READY");  // Send sync signal
}

void loop() {
  // Read DS18B20 temperature
  sensors.requestTemperatures();
  float tempC = sensors.getTempCByIndex(0);

  // Read TDS sensor (A0) - TDS Meter V1.0
  int rawTDS = 0;
  for (int i = 0; i < SAMPLES; i++) {
    rawTDS += analogRead(TDS_PIN);
    delayMicroseconds(100);
  }
  rawTDS /= SAMPLES;  // Average the samples
  
  float voltageTDS = (rawTDS / (float)ADC_RES) * VREF;
  
  float tds = 0;
  // Only calculate TDS if voltage is above minimum (sensor connected)
  // TDS module should output at least 1.0V when powered and in water
  if (voltageTDS >= MIN_VOLTAGE) {
    tds = (voltageTDS * TDS_FACTOR * 1000) / (1.0 + TEMP_COEFF * (tempC - 25.0));
  }

  // Optimized output: comma-separated values for efficient RPi 5 parsing
  if (tempC != DEVICE_DISCONNECTED_C && voltageTDS > 0) {
    Serial.print(tempC, 2);
    Serial.print(",");
    Serial.print(tds, 1);
    Serial.print(",");
    Serial.println(rawTDS);  // println ensures proper line ending
  } else {
    Serial.println("ERR");
  }

  delay(1000);
}
