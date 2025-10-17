namespace Gateway.Configuration;

public class AppSettings
{
    public string ApiBaseUrl { get; set; } = "http://api:8000";
    public string MqttBroker { get; set; } = "broker";
    public int MqttPort { get; set; } = 1883;

    public static AppSettings LoadFromEnvironment()
    {
        return new AppSettings
        {
            ApiBaseUrl = Environment.GetEnvironmentVariable("API_BASE") ?? "http://api:8000",
            MqttBroker = Environment.GetEnvironmentVariable("MQTT_BROKER") ?? "broker",
            MqttPort = int.Parse(Environment.GetEnvironmentVariable("MQTT_PORT") ?? "1883")
        };
    }
}
