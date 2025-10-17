namespace Gateway.Services.Interfaces;

public interface ICommandService
{
    Task<bool> SendCommandAsync(string deviceId, string command);
}