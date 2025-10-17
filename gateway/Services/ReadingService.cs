using System.Xml.Linq;
using Gateway.Models;
using Gateway.Services.Interfaces;

namespace Gateway.Services;

public class ReadingService : IReadingService
{
    private readonly IApiClient _apiClient;
    private readonly ILogger<ReadingService> _logger;

    public ReadingService(IApiClient apiClient, ILogger<ReadingService> logger)
    {
        _apiClient = apiClient;
        _logger = logger;
    }

    public async Task<XDocument> ExportToXmlAsync(int limit = 50)
    {
        try
        {
            var readings = await _apiClient.GetReadingsAsync(limit: limit);

            var root = new XElement("readings",
                readings.Select(r => new XElement("reading",
                    new XAttribute("device_id", r.device_id),
                    new XAttribute("ts", r.ts),
                    new XElement("temperature", r.temperature),
                    new XElement("humidity", r.humidity),
                    new XElement("status", r.status ?? string.Empty)
                ))
            );

            var document = new XDocument(
                new XDeclaration("1.0", "utf-8", "yes"),
                root
            );

            _logger.LogInformation("Exported {Count} readings to XML", readings.Count);
            return document;
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Failed to export readings to XML");
            throw;
        }
    }
}
