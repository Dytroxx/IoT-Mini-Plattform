<script setup lang="ts">
import { computed } from 'vue';
import type { AnomalyStats } from '../types/anomaly';

const props = defineProps<{
  stats: AnomalyStats | null;
}>();

const hasData = computed(() => props.stats && props.stats.total_anomalies > 0);

const timeSinceFirst = computed(() => {
  if (!props.stats?.first_detected) return 'N/A';
  const ms = Date.now() - new Date(props.stats.first_detected).getTime();
  const minutes = Math.floor(ms / 60000);
  return minutes < 60 ? `${minutes}m ago` : `${Math.floor(minutes / 60)}h ago`;
});
</script>

<template>
  <div class="stats-panel">
    <h2>📊 Anomaly Statistics (Last Hour)</h2>
    
    <div v-if="hasData" class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">Total Anomalies</div>
        <div class="stat-value">{{ stats?.total_anomalies }}</div>
      </div>
      
      <div class="stat-card">
        <div class="stat-label">Affected Devices</div>
        <div class="stat-value">{{ stats?.affected_devices }}</div>
      </div>
      
      <div class="stat-card">
        <div class="stat-label">Avg Score</div>
        <div class="stat-value">{{ stats?.avg_score.toFixed(3) }}</div>
      </div>
      
      <div class="stat-card">
        <div class="stat-label">First Detected</div>
        <div class="stat-value small">{{ timeSinceFirst }}</div>
      </div>
    </div>
    
    <div v-else class="empty-state">
      No anomalies detected in the last hour ✨
    </div>
  </div>
</template>

<style scoped>
.stats-panel {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 1.5rem;
  border-radius: 12px;
  color: white;
  margin-bottom: 1.5rem;
}

.stats-panel h2 {
  margin: 0 0 1rem 0;
  font-size: 1.25rem;
  font-weight: 600;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 1rem;
}

.stat-card {
  background: rgba(255, 255, 255, 0.15);
  padding: 1rem;
  border-radius: 8px;
  backdrop-filter: blur(10px);
}

.stat-label {
  font-size: 0.875rem;
  opacity: 0.9;
  margin-bottom: 0.5rem;
}

.stat-value {
  font-size: 1.75rem;
  font-weight: 700;
}

.stat-value.small {
  font-size: 1.25rem;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  font-size: 1.125rem;
  opacity: 0.9;
}
</style>
