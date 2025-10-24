<script setup lang="ts">
import { ref } from 'vue';
import AnomalyDashboard from './src/components/AnomalyDashboard.vue';

interface Reading {
  device_id: string;
  ts: string;
  temperature: number;
  humidity: number;
  status: string;
  raw?: {
    ml_analysis?: {
      prediction: string;
      confidence: number;
    };
  };
}

const activeTab = ref<'telemetry' | 'anomalies' | 'commands'>('anomalies');
const readings = ref<Reading[]>([]);
const device = ref('sim-001');
const cmd = ref('led_on');

async function loadTelemetry() {
  const res = await fetch('/api/readings?limit=50');
  readings.value = await res.json();
}

async function sendCommand() {
  await fetch(`/command/${device.value}/${cmd.value}`, { method: 'POST' });
  alert(`Command "${cmd.value}" sent to ${device.value}`);
}
</script>

<template>
  <main class="app-container">
    <nav class="tab-nav">
      <button 
        :class="{ active: activeTab === 'anomalies' }"
        @click="activeTab = 'anomalies'"
      >
        🤖 ML Anomalies
      </button>
      <button 
        :class="{ active: activeTab === 'telemetry' }"
        @click="activeTab = 'telemetry'; loadTelemetry()"
      >
        📊 Telemetry
      </button>
      <button 
        :class="{ active: activeTab === 'commands' }"
        @click="activeTab = 'commands'"
      >
        🎮 Commands
      </button>
    </nav>

    <!-- ML Anomalies Tab -->
    <div v-show="activeTab === 'anomalies'">
      <AnomalyDashboard />
    </div>

    <!-- Telemetry Tab (existing) -->
    <div v-show="activeTab === 'telemetry'" class="tab-content">
      <h1>📊 IoT Telemetry Dashboard</h1>
      <button @click="loadTelemetry" class="action-btn">Refresh Data</button>
      
      <table class="data-table">
        <thead>
          <tr>
            <th>Device</th>
            <th>Timestamp</th>
            <th>Temp</th>
            <th>Humidity</th>
            <th>Status</th>
            <th>ML Confidence</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in readings" :key="r.device_id + r.ts"
              :class="{ anomaly: r.status?.includes('ANOMALY') }">
            <td>{{ r.device_id }}</td>
            <td>{{ new Date(r.ts).toLocaleTimeString() }}</td>
            <td>{{ Number(r.temperature).toFixed(2) }}°C</td>
            <td>{{ Number(r.humidity).toFixed(2) }}%</td>
            <td>{{ r.status }}</td>
            <td>
              <span v-if="r.raw?.ml_analysis">
                {{ (r.raw.ml_analysis.confidence * 100).toFixed(0) }}%
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Commands Tab (existing) -->
    <div v-show="activeTab === 'commands'" class="tab-content">
      <h1>🎮 Device Commands</h1>
      <div class="command-form">
        <input v-model="device" placeholder="Device ID" />
        <select v-model="cmd">
          <option value="led_on">LED On</option>
          <option value="led_off">LED Off</option>
          <option value="reset">Reset</option>
        </select>
        <button @click="sendCommand" class="action-btn">Send Command</button>
      </div>
    </div>
  </main>
</template>

<style>
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
  background: #f3f4f6;
  color: #1f2937;
}

.app-container {
  min-height: 100vh;
}

.tab-nav {
  background: white;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  display: flex;
  gap: 0;
  position: sticky;
  top: 0;
  z-index: 100;
}

.tab-nav button {
  flex: 1;
  padding: 1rem 2rem;
  border: none;
  background: white;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  border-bottom: 3px solid transparent;
}

.tab-nav button:hover {
  background: #f9fafb;
}

.tab-nav button.active {
  border-bottom-color: #667eea;
  color: #667eea;
}

.tab-content {
  max-width: 1400px;
  margin: 2rem auto;
  padding: 0 2rem;
}

.tab-content h1 {
  font-size: 2rem;
  margin-bottom: 1.5rem;
}

.action-btn {
  padding: 0.75rem 1.5rem;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.action-btn:hover {
  background: #5a67d8;
}

.data-table {
  width: 100%;
  background: white;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  margin-top: 1rem;
}

.data-table th,
.data-table td {
  padding: 1rem;
  text-align: left;
  border-bottom: 1px solid #e5e7eb;
}

.data-table th {
  background: #f9fafb;
  font-weight: 600;
  color: #374151;
}

.data-table tr.anomaly {
  background: #fee2e2;
}

.command-form {
  display: flex;
  gap: 1rem;
  margin-top: 1rem;
}

.command-form input,
.command-form select {
  padding: 0.75rem;
  border: 2px solid #e5e7eb;
  border-radius: 8px;
  font-size: 1rem;
}

.command-form input {
  flex: 1;
}
</style>
