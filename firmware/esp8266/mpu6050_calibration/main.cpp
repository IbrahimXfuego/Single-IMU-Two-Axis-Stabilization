#include <Arduino.h>
#include <Wire.h>

namespace {
constexpr uint8_t WhoAmI = 0x75;
constexpr uint8_t Mpu6050Identity = 0x68;
constexpr uint8_t Mpu6500Identity = 0x70;
constexpr uint8_t PowerManagement = 0x6B;
constexpr uint8_t PowerManagement2 = 0x6C;
constexpr uint8_t SampleRateDivider = 0x19;
constexpr uint8_t FilterConfig = 0x1A;
constexpr uint8_t GyroConfig = 0x1B;
constexpr uint8_t AccelConfig = 0x1C;
constexpr uint8_t AccelFilterConfig = 0x1D;
constexpr uint8_t InterruptPinConfig = 0x37;
constexpr uint8_t InterruptEnable = 0x38;
constexpr uint8_t InterruptStatus = 0x3A;
constexpr uint8_t FirstOutputRegister = 0x3B;
constexpr uint32_t PollIntervalUs = 1000;

uint8_t deviceAddress;
uint8_t deviceIdentity;
uint32_t nextPollUs;
uint32_t lastSampleUs;
uint32_t sequence;
uint8_t readErrors;

bool readRegisters(uint8_t address, uint8_t reg, uint8_t* buffer, uint8_t size) {
    Wire.beginTransmission(address);
    Wire.write(reg);
    if (Wire.endTransmission(false) != 0 || Wire.requestFrom(address, size) != size) {
        return false;
    }
    for (uint8_t i = 0; i < size; ++i) {
        buffer[i] = Wire.read();
    }
    return true;
}

bool writeRegister(uint8_t reg, uint8_t value) {
    Wire.beginTransmission(deviceAddress);
    Wire.write(reg);
    Wire.write(value);
    return Wire.endTransmission() == 0;
}

bool configureRegister(uint8_t reg, uint8_t value) {
    uint8_t observed;
    return writeRegister(reg, value)
        && readRegisters(deviceAddress, reg, &observed, 1)
        && observed == value;
}

bool initializeSensor() {
    deviceAddress = 0;
    for (const uint8_t candidate : {0x68, 0x69}) {
        uint8_t identity;
        if (!readRegisters(candidate, WhoAmI, &identity, 1)) {
            continue;
        }
        Serial.printf("# address=0x%02X WHO_AM_I=0x%02X\n", candidate, identity);
        if (identity == Mpu6050Identity || identity == Mpu6500Identity) {
            deviceAddress = candidate;
            deviceIdentity = identity;
            break;
        }
    }
    if (!deviceAddress || !writeRegister(PowerManagement, 0x80)) {
        return false;
    }
    delay(100);  // Allow the sensor to finish resetting before configuring it.
    return configureRegister(PowerManagement, 0x01)   // Awake, gyro PLL clock.
        && configureRegister(PowerManagement2, 0x00)  // Enable all axes.
        && configureRegister(FilterConfig, 0x03)      // Gyro DLPF near 42 Hz.
        && configureRegister(SampleRateDivider, 9)    // 1 kHz / (1 + 9).
        && configureRegister(GyroConfig, 0x00)        // +/-250 degrees/s.
        && configureRegister(AccelConfig, 0x00)       // +/-2 g.
        && (deviceIdentity != Mpu6500Identity
            || configureRegister(AccelFilterConfig, 0x03))  // MPU-6500 accel DLPF at 41 Hz.
        && configureRegister(InterruptPinConfig, 0x00)
        && configureRegister(InterruptEnable, 0x01);  // Poll data-ready status.
}

int signedWord(const uint8_t* bytes) {
    const int value = (bytes[0] << 8) | bytes[1];
    return value >= 32768 ? value - 65536 : value;
}

void reportFailure(const char* message) {
    Serial.printf("# error=%s\n", message);
    if (++readErrors >= 3) {
        deviceAddress = 0;
    }
}
}  // namespace

void setup() {
    Serial.begin(115200);
    Wire.begin(4, 5);  // SDA (D2), SCL (D1)
    Wire.setClock(100000);
}

void loop() {
    if (deviceAddress == 0) {
        if (!initializeSensor()) {
            deviceAddress = 0;
            Serial.println(F("# error=IMU initialization failed"));
            delay(1000);
            return;
        }
        Serial.println(deviceIdentity == Mpu6500Identity
            ? F("# stream=mpu6500_raw_v1") : F("# stream=mpu6050_raw_v1"));
        nextPollUs = lastSampleUs = micros();
        readErrors = 0;
    }

    const uint32_t nowUs = micros();
    if (static_cast<int32_t>(nowUs - nextPollUs) < 0) {
        yield();
        return;
    }
    nextPollUs = nowUs + PollIntervalUs;
    uint8_t status;
    if (!readRegisters(deviceAddress, InterruptStatus, &status, 1)) {
        reportFailure("I2C status read failed");
        return;
    }
    if (!(status & 0x01)) {
        if (nowUs - lastSampleUs > 100000UL) {
            reportFailure("IMU data-ready timeout");
        }
        return;
    }

    const uint32_t sampleUs = micros();  // ESP8266 observed the ready flag.
    const uint32_t sampleSequence = sequence++;
    uint8_t bytes[14];
    if (!readRegisters(deviceAddress, FirstOutputRegister, bytes, sizeof(bytes))) {
        reportFailure("I2C sample read failed");
        return;
    }
    lastSampleUs = sampleUs;
    readErrors = 0;
    Serial.printf("%lu,%lu,%d,%d,%d,%d,%d,%d,%d,%u\n",
        static_cast<unsigned long>(sampleSequence), static_cast<unsigned long>(sampleUs),
        signedWord(bytes), signedWord(bytes + 2), signedWord(bytes + 4),
        signedWord(bytes + 8), signedWord(bytes + 10), signedWord(bytes + 12),
        signedWord(bytes + 6), static_cast<unsigned>(deviceIdentity));
}
