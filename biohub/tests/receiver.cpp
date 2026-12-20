// Host fixture for the serial and telemetry functions from ESP32Hub.ino.
#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <sstream>
#include <string>

using std::isfinite;

static uint32_t clock_ms = 0;
uint32_t millis() { return clock_ms; }

struct WebServer {
    explicit WebServer(int) {}
};
struct Aht20 {
    float temperature = 26.2f;
    float humidity = 58.5f;
};
struct Bh1750 {
    float lux = 0.0f;
};

struct MockSerial {
    std::string bytes;
    size_t index = 0;
    bool available() const { return index < bytes.size(); }
    int read() { return static_cast<unsigned char>(bytes.at(index++)); }
    // Keep the host test independent of access-point credentials.
    void printf(const char*, ...) {}
    void println(const char*) {}
} Serial;

#include "receiver.inc"

int main() {
    // Each event carries an unsigned millisecond timestamp and a hex payload.
    // An empty payload polls the device without any incoming serial bytes.
    // Optional ambient readings follow a tab. They replace only the host mocks.
    std::string event;
    while (std::getline(std::cin, event)) {
        const size_t tab = event.find('\t');
        if (tab != std::string::npos) {
            std::istringstream ambient(event.substr(tab + 1));
            if (!(ambient >> temperatureHumidity.temperature
                          >> temperatureHumidity.humidity >> light.lux)) return 1;
            event.resize(tab);
        }
        const size_t sep = event.find(' ');
        if (sep == std::string::npos || (event.size() - sep - 1) % 2) return 1;
        clock_ms = static_cast<uint32_t>(std::stoul(event.substr(0, sep)));
        Serial.bytes.clear();
        Serial.index = 0;
        for (size_t i = sep + 1; i < event.size(); i += 2) {
            Serial.bytes.push_back(static_cast<char>(std::stoi(event.substr(i, 2), nullptr, 16)));
        }
        while (Serial.available()) readBridge();
        char snapshot[256];
        encodeSnapshot(snapshot, sizeof snapshot);
        std::cout << snapshot << '\n';
    }
}
