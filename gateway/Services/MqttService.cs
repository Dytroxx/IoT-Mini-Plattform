using MQTTnet;
using MQTTnet.Client;
using Gateway.Configuration;
using Gateway.Services.Interfaces;

namespace Gateway.Services;

public class MqttService : IMqttService, IDisposable
{
    private readonly IMqttClient _mqttClient;
    private readonly AppSettings _settings;
    private readonly ILogger<MqttService> _logger;
    private bool _isConnected;

    public MqttService(AppSettings settings, ILogger<MqttService> logger)
    {
        _settings = settings;
        _logger = logger;
        _mqttClient = new MqttFactory().CreateMqttClient();
    }

    public async Task InitializeAsync()
    {
        try
        {
            var options = new MqttClientOptionsBuilder()
                .WithTcpServer(_settings.MqttBroker, _settings.MqttPort)
                .WithCleanSession()
                .Build();

            await _mqttClient.ConnectAsync(options);
            _isConnected = true;
            _logger.LogInformation("Connected to MQTT broker at {Broker}:{Port}", 
                _settings.MqttBroker, _settings.MqttPort);
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Failed to connect to MQTT broker");
            _isConnected = false;
            throw;
        }
    }

    public async Task<bool> PublishAsync(string topic, string payload)
    {
        try
        {
            if (!_isConnected)
            {
                _logger.LogWarning("MQTT client not connected. Attempting to reconnect...");
                await InitializeAsync();
            }

            var message = new MqttApplicationMessageBuilder()
                .WithTopic(topic)
                .WithPayload(payload)
                .WithQualityOfServiceLevel(MQTTnet.Protocol.MqttQualityOfServiceLevel.AtLeastOnce)
                .Build();

            await _mqttClient.PublishAsync(message);
            _logger.LogInformation("Published message to topic: {Topic}", topic);
            return true;
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Failed to publish message to topic: {Topic}", topic);
            return false;
        }
    }

    public Task<bool> IsConnectedAsync()
    {
        return Task.FromResult(_isConnected && _mqttClient.IsConnected);
    }

    public void Dispose()
    {
        _mqttClient?.DisconnectAsync().Wait();
        _mqttClient?.Dispose();
    }
}
