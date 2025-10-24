<script setup lang="ts">
import { computed } from 'vue';
import type { Anomaly } from '../types/anomaly';
import SentimentBadge from './SentimentBadge.vue';
import { getSeverityColor, formatAnomalyScore } from '../utils/sentiment';

const props = defineProps<{
  anomaly: Anomaly;
}>();

const severityColor = computed(() => getSeverityColor(props.anomaly.severity));
const formattedTime = computed(() => {
  const date = new Date(props.anomaly.ts);
  return date.toLocaleTimeString('de-DE', { 
    hour: '2-digit', 
    minute: '2-digit',
    second: '2-digit'
  });
});
</script>

<template>
  <div class="anomaly-card" :style="{ borderLeftColor: severityColor }">
    <div class="card-header">
      <div class="device-info">
        <span class="device-id">🔌 {{ anomaly.device_id }}</span>
        <span class="timestamp">{{ formattedTime }}</span>
      </div>
      <SentimentBadge 
        :label="anomaly.sentiment_label" 
        :score="anomaly.sentiment_score" 
      />
    </div>
    
    <div class="card-body">
      <div class="severity-badge" :style="{ backgroundColor: severityColor }">
        {{ anomaly.severity.toUpperCase() }}
      </div>
      
      <div class="features">
        <div class="feature">
          <span class="icon">🌡️</span>
          <span class="value">{{ anomaly.features.temperature.toFixed(2) }}°C</span>
        </div>
        <div class="feature">
          <span class="icon">💧</span>
          <span class="value">{{ anomaly.features.humidity.toFixed(2) }}%</span>
        </div>
        <div class="feature">
          <span class="icon">📊</span>
          <span class="value">{{ anomaly.features.pressure.toFixed(2) }} hPa</span>
        </div>
      </div>
      
      <div class="score-info">
        Anomaly Score: <strong>{{ formatAnomalyScore(anomaly.anomaly_score) }}</strong>
      </div>
    </div>
  </div>
</template>

<style scoped>
.anomaly-card {
  background: white;
  border-radius: 8px;
  padding: 1.25rem;
  border-left: 4px solid;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  transition: transform 0.2s, box-shadow 0.2s;
}

.anomaly-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.device-info {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.device-id {
  font-weight: 600;
  font-size: 1rem;
}

.timestamp {
  font-size: 0.875rem;
  color: #6b7280;
}

.card-body {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.severity-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: 4px;
  color: white;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.5px;
  width: fit-content;
}

.features {
  display: flex;
  gap: 1.5rem;
}

.feature {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.feature .icon {
  font-size: 1.25rem;
}

.feature .value {
  font-weight: 500;
  color: #374151;
}

.score-info {
  font-size: 0.875rem;
  color: #6b7280;
  padding-top: 0.75rem;
  border-top: 1px solid #e5e7eb;
}

.score-info strong {
  color: #1f2937;
  font-family: 'Courier New', monospace;
}
</style>
