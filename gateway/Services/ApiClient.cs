using System.Text.Json;
using Gateway.Models;
using Gateway.Services.Interfaces;

namespace Gateway.Services;

public class ApiClient : IApiClient
{
    private readonly HttpClient _httpClient;
    private readonly ILogger<ApiClient> _logger;
    private readonly JsonSerializerOptions _jsonOptions;

    public ApiClient(HttpClient httpClient, ILogger<ApiClient> logger)
    {
        _httpClient = httpClient;
        _logger = logger;
        _jsonOptions = new JsonSerializerOptions
        {
            PropertyNameCaseInsensitive = true
        };
    }

    public async Task<List<Reading>> GetReadingsAsync(string? deviceId = null, int limit = 50)
    {
        try
        {
            var url = $"/api/readings?limit={limit}";
            if (!string.IsNullOrEmpty(deviceId))
            {
                url += $"&device_id={deviceId}";
            }

            var response = await _httpClient.GetAsync(url);
            response.EnsureSuccessStatusCode();

            var content = await response.Content.ReadAsStringAsync();
            var readings = JsonSerializer.Deserialize<List<Reading>>(content, _jsonOptions);

            _logger.LogInformation("Fetched {Count} readings from API", readings?.Count ?? 0);
            return readings ?? new List<Reading>();
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Failed to fetch readings from API");
            throw;
        }
    }
}
