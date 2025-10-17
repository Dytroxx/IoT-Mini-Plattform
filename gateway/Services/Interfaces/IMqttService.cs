namespace Gateway.Services.Interfaces;

public interface IMqttService
{
    Task InitializeAsync();
    Task<bool> PublishAsync(string topic, string payload);
    Task<bool> IsConnectedAsync();
}