#include <Arduino.h>
#include <Wire.h>

void setup() {
    Serial.begin(115200);
    Wire.begin(4, 5);  // SDA (D2), SCL (D1)
    Wire.setClock(100000);
}

void loop() {
    Serial.println(F("Scanning I2C bus at 100 kHz"));
    int devices = 0;
    for (uint8_t address = 0x08; address <= 0x77; ++address) {
        Wire.beginTransmission(address);
        const uint8_t status = Wire.endTransmission();
        if (status == 0) {
            Serial.printf("Found device at 0x%02X\n", address);
            ++devices;
        } else if (status != 2) {
            Serial.printf("I2C error %u at 0x%02X\n", status, address);
        }
    }
    Serial.printf("Scan complete, %d device(s) acknowledged\n\n", devices);
    delay(2000);
}
