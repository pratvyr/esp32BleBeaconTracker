// ESP32 BLE beacon scanner sketch.
// NOT hardware-validated: written from the ESP32 Arduino BLE examples and
// checked by reading, not flashed on a board yet. Treat timing choices
// as a starting point.
//
// It scans for advertisements and prints one CSV line per sighting over
// serial: timestamp_ms,mac,rssi,adv_hex
// The Python side does parsing/distance/presence so firmware stays dumb.

#include <BLEDevice.h>
#include <BLEScan.h>
#include <BLEAdvertisedDevice.h>

static const int SCAN_SECONDS = 5;
static BLEScan* scanner = nullptr;

class ScanCallbacks : public BLEAdvertisedDeviceCallbacks {
  void onResult(BLEAdvertisedDevice device) override {
    String mac = device.getAddress().toString().c_str();
    mac.toUpperCase();
    Serial.print(millis()); Serial.print(",");
    Serial.print(mac); Serial.print(",");
    Serial.print(device.getRSSI()); Serial.print(",");
    uint8_t* payload = device.getPayload();
    size_t len = device.getPayloadLength();
    for (size_t i = 0; i < len; i++) {
      if (payload[i] < 0x10) Serial.print("0");
      Serial.print(payload[i], HEX);
    }
    Serial.println();
  }
};

void setup() {
  Serial.begin(115200);
  BLEDevice::init("ble-beacon-tracker");
  scanner = BLEDevice::getScan();
  scanner->setAdvertisedDeviceCallbacks(new ScanCallbacks(), true);
  scanner->setActiveScan(true);
  scanner->setInterval(100);
  scanner->setWindow(99);
  Serial.println("# scanning");
}

void loop() {
  scanner->start(SCAN_SECONDS, false);
  scanner->clearResults();
}
