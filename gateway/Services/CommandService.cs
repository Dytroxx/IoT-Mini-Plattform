using System.Text.Json;
using Gateway.Services.Interfaces;

namespace Gateway.Services;

public class CommandService : ICommandService
{
    private readonly IMqttService _mqttService;
    private readonly ILogger<CommandService> _logger;

    public CommandService(IMqttService mqttService, ILogger<CommandService> logger)
    {
        _mqttService = mqttService;
        _logger = logger;
    }

    public async Task<bool> SendCommandAsync(string deviceId, string command)
    {
        try
        {
            if (string.IsNullOrWhiteSpace(deviceId))
            {
                _logger.LogWarning("Device ID cannot be empty");
                return false;
            }

            if (string.IsNullOrWhiteSpace(command))
            {
                _logger.LogWarning("Command cannot be empty");
                return false;
            }

            var topic = $"sensors/{deviceId}/commands";
            var payload = JsonSerializer.Serialize(new { command });

            var success = await _mqttService.PublishAsync(topic, payload);
            
            if (success)
            {
                _logger.LogInformation("Sent command '{Command}' to device '{DeviceId}'", 
                    command, deviceId);
            }

            return success;
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Failed to send command '{Command}' to device '{DeviceId}'", 
                command, deviceId);
            return false;
        }
    }
}
