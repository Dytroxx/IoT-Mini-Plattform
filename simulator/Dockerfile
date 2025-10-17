FROM debian:stable-slim as build
RUN apt-get update && apt-get install -y --no-install-recommends \
    g++ cmake make pkg-config libssl-dev libpaho-mqttpp-dev libpaho-mqtt-dev nlohmann-json3-dev \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY CMakeLists.txt .
COPY src ./src
RUN cmake -S . -B build && cmake --build build --config Release

FROM debian:stable-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpaho-mqttpp3-1 libpaho-mqtt1.3 \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build /src/build/sim /usr/local/bin/sim
CMD ["/usr/local/bin/sim"]