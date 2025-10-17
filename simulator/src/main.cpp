#include <chrono>
#include <thread>
#include <random>
#include <cstdlib>
#include <string>
#include <iostream>
#include <nlohmann/json.hpp>
#include <mqtt/client.h>

int main() {
    std::string broker = std::getenv("MQTT_BROKER") ? std::getenv("MQTT_BROKER") : std::string("broker");
    std::string deviceId = std::getenv("DEVICE_ID") ? std::getenv("DEVICE_ID") : std::string("sim-001");
    std::string addr = "tcp://" + broker + ":1883";

    mqtt::client cli(addr, deviceId);
    mqtt::connect_options connOpts;
    connOpts.set_clean_session(true);
    cli.connect(connOpts);

    std::cout << "Connected to MQTT broker at " << addr << std::endl;
    std::cout << "Device ID: " << deviceId << std::endl;
    std::cout << "Publishing with QoS 0 (debug), QoS 1 (telemetry), QoS 2 (alerts)" << std::endl;

    std::mt19937 rng{std::random_device{}()};
    std::normal_distribution<double> temp(22.0, 0.5);
    std::normal_distribution<double> hum(45.0, 2.0);
    std::normal_distribution<double> pressure(1013.25, 5.0);
    std::uniform_real_distribution<double> voltage(3.0, 4.2);
    std::uniform_int_distribution<int> rssi(-90, -30);
    
    int counter = 0;

    while (true) {
        // QoS 0 - Debug/diagnostic data (fire-and-forget, may be lost)
        // Published every cycle - less critical data
        {
            nlohmann::json debug{
                {"ts", nullptr},
                {"type", "debug"},
                {"qos", 0},
                {"uptime_seconds", counter * 2},
                {"memory_free_kb", 45000 + (rng() % 5000)},
                {"rssi_dbm", rssi(rng)},
                {"battery_voltage", voltage(rng)}
            };
            auto topic = "sensors/" + deviceId + "/debug";
            auto payload = debug.dump();
            cli.publish(topic, payload.c_str(), payload.size(), 0, false);
            std::cout << "[QoS 0] Debug data published" << std::endl;
        }

        // QoS 1 - Regular telemetry data (at-least-once delivery)
        // This is the main sensor data - important but can tolerate duplicates
        {
            nlohmann::json telemetry{
                {"ts", nullptr},
                {"type", "telemetry"},
                {"qos", 1},
                {"temperature", temp(rng)},
                {"humidity", hum(rng)},
                {"pressure", pressure(rng)},
                {"status", "ok"}
            };
            auto topic = "sensors/" + deviceId + "/telemetry";
            auto payload = telemetry.dump();
            cli.publish(topic, payload.c_str(), payload.size(), 1, false);
            std::cout << "[QoS 1] Telemetry data published (temp: " 
                      << telemetry["temperature"] << "°C)" << std::endl;
        }

        // QoS 2 - Critical alerts (exactly-once delivery)
        // Only publish when thresholds are exceeded
        double currentTemp = temp(rng);
        double currentHum = hum(rng);
        
        if (counter % 10 == 0 || currentTemp > 23.0 || currentHum > 50.0) {
            nlohmann::json alert{
                {"ts", nullptr},
                {"type", "alert"},
                {"qos", 2},
                {"severity", currentTemp > 23.0 ? "high" : "medium"},
                {"message", currentTemp > 23.0 
                    ? "Temperature threshold exceeded" 
                    : "Periodic health check"},
                {"temperature", currentTemp},
                {"humidity", currentHum},
                {"alert_id", counter}
            };
            auto topic = "sensors/" + deviceId + "/alerts";
            auto payload = alert.dump();
            cli.publish(topic, payload.c_str(), payload.size(), 2, false);
            std::cout << "[QoS 2] ALERT published: " << alert["message"] << std::endl;
        }

        counter++;
        std::this_thread::sleep_for(std::chrono::seconds(2));
    }

    // cli.disconnect();
    return 0;
}