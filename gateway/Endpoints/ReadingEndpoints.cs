using Gateway.Services.Interfaces;

namespace Gateway.Endpoints;

public static class ReadingEndpoints
{
    public static void MapReadingEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/export.xml", ExportXml)
            .WithName("ExportReadingsAsXml")
            .WithTags("Export")
            .Produces<string>(StatusCodes.Status200OK, "application/xml")
            .Produces(StatusCodes.Status500InternalServerError);
    }

    private static async Task<IResult> ExportXml(
        IReadingService readingService,
        ILogger<Program> logger,
        int limit = 50)
    {
        try
        {
            var xml = await readingService.ExportToXmlAsync(limit);
            return Results.Content(xml.ToString(), "application/xml");
        }
        catch (Exception ex)
        {
            logger.LogError(ex, "Error exporting readings to XML");
            return Results.Problem(
                detail: "Failed to export readings",
                statusCode: StatusCodes.Status500InternalServerError
            );
        }
    }
}
