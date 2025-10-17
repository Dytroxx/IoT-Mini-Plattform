using Gateway.Models;

namespace Gateway.Services.Interfaces;

public interface IApiClient
{
    Task<List<Reading>> GetReadingsAsync(string? deviceId = null, int limit = 50);
}