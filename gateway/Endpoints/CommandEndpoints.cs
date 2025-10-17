using Gateway.Services.Interfaces;

namespace Gateway.Endpoints;

public static class CommandEndpoints
{
    public static void MapCommandEndpoints(this IEndpointRouteBuilder endpoints)
    {
        var group = endpoints.MapGroup("/command")
            .WithTags("Commands");

        group.MapPost("/{deviceId}/{cmd}", SendCommand)
            .WithName("SendDeviceCommand")
            .Produces<CommandResponse>(StatusCodes.Status200OK)
            .Produces(StatusCodes.Status400BadRequest)
            .Produces(StatusCodes.Status500InternalServerError);
    }

    private static async Task<IResult> SendCommand(
        string deviceId,
        string cmd,
        ICommandService commandService,
        ILogger<Program> logger)
    {
        try
        {
            if (string.IsNullOrWhiteSpace(deviceId))
            {
                return Results.BadRequest(new { error = "Device ID is required" });
            }

            if (string.IsNullOrWhiteSpace(cmd))
            {
                return Results.BadRequest(new { error = "Command is required" });
            }

            var success = await commandService.SendCommandAsync(deviceId, cmd);

            if (success)
            {
                return Results.Ok(new CommandResponse(true, deviceId, cmd));
            }

            return Results.Problem(
                detail: "Failed to send command",
                statusCode: StatusCodes.Status500InternalServerError
            );
        }
        catch (Exception ex)
        {
            logger.LogError(ex, "Error sending command to device {DeviceId}", deviceId);
            return Results.Problem(
                detail: "An error occurred while sending the command",
                statusCode: StatusCodes.Status500InternalServerError
            );
        }
    }

    private record CommandResponse(bool sent, string deviceId, string command);
}
