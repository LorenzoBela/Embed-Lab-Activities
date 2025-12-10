/*
 * Arduino TDS + DS18B20 Sensor Reader
 * Sends data to Raspberry Pi via USB Serial
 * 
 * Wiring:
 *   TDS: Signal -> A0, VCC -> 5V, GND -> GND
 *   DS18B20: Data -> D2 (with 4.7k pull-up), VCC -> 5V, GND -> GND
 */

#include <OneWire.h>
#include <DallasTemperature.h>

#define TDS_PIN A0
#define TEMP_PIN 2

OneWire oneWire(TEMP_PIN);
DallasTemperature tempSensor(&oneWire);

void setup() {
  Serial.begin(9600);
  tempSensor.begin();
}

void loop() {
  // Read temperature
  tempSensor.requestTemperatures();
  float temp = tempSensor.getTempCByIndex(0);
  if (temp == -127.0) temp = 25.0;  // Default if disconnected
  
  // Read TDS
  int rawTDS = analogRead(TDS_PIN);
  float voltage = rawTDS * 5.0 / 1024.0;
  float compensation = 1.0 + 0.02 * (temp - 25.0);
  float tds = (133.42 * pow(voltage/compensation, 3) 
             - 255.86 * pow(voltage/compensation, 2) 
             + 857.39 * (voltage/compensation)) * 0.5;
  if (tds < 0) tds = 0;
  
  // Send data
  Serial.print(temp, 2);
  Serial.print(",");
  Serial.println(tds, 2);
  
  delay(1000);
}
