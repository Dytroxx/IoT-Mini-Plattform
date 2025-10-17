namespace Gateway.Models;

public record Reading(
    string device_id,
    string ts,
    double temperature,
    double humidity,
    string? status
);
