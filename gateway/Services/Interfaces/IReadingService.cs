using System.Xml.Linq;

namespace Gateway.Services.Interfaces;

public interface IReadingService
{
    Task<XDocument> ExportToXmlAsync(int limit = 50);
}