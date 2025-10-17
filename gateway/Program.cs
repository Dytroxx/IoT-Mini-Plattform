using Gateway.Configuration;
using Gateway.Endpoints;
using Gateway.Services;
using Gateway.Services.Interfaces;

var builder = WebApplication.CreateBuilder(args);

// Load configuration
var appSettings = AppSettings.LoadFromEnvironment();

// Register services
builder.Services.AddSingleton(appSettings);

// HTTP Client for API calls
builder.Services.AddHttpClient<IApiClient, ApiClient>(client =>
{
    client.BaseAddress = new Uri(appSettings.ApiBaseUrl);
    client.Timeout = TimeSpan.FromSeconds(30);
});

// Business logic services
builder.Services.AddSingleton<IReadingService, ReadingService>();
builder.Services.AddSingleton<ICommandService, CommandService>();

// MQTT service
builder.Services.AddSingleton<IMqttService, MqttService>();

// OpenAPI/Swagger for documentation
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(c =>
{
    c.SwaggerDoc("v1", new() 
    { 
        Title = "IoT Gateway API", 
        Version = "v1",
        Description = "Gateway service for IoT device management and data export"
    });
});

var app = builder.Build();

// Initialize MQTT connection
var mqttService = app.Services.GetRequiredService<IMqttService>();
await mqttService.InitializeAsync();

// Enable Swagger in development
if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

// Health check endpoint
app.MapGet("/health", async (IMqttService mqtt) =>
{
    var isConnected = await mqtt.IsConnectedAsync();
    return Results.Ok(new 
    { 
        status = "healthy",
        mqttConnected = isConnected,
        timestamp = DateTime.UtcNow
    });
}).WithTags("Health");

// Map endpoint groups
app.MapReadingEndpoints();
app.MapCommandEndpoints();

app.Run();