<script setup lang="ts">
import { ref } from 'vue';
import { useAnomalies } from '../composables/useAnomalies';
import StatsPanel from './StatsPanel.vue';
import AnomalyCard from './AnomalyCard.vue';

const { anomalies, stats, loading, error, refresh } = useAnomalies(true, 5000);

const filterDevice = ref('');
const filterSeverity = ref('');

async function applyFilters() {
  const { fetchAnomalies } = useAnomalies(false);
  await fetchAnomalies(
    filterDevice.value || undefined,
    filterSeverity.value || undefined
  );
}
</script>

<template>
  <div class="anomaly-dashboard">
    <div class="dashboard-header">
      <h1>🤖 ML Anomaly Detection Dashboard</h1>
      <button @click="refresh" :disabled="loading" class="refresh-btn">
        {{ loading ? '⏳ Loading...' : '🔄 Refresh' }}
      </button>
    </div>

    <StatsPanel :stats="stats" />

    <div class="filters">
      <input 
        v-model="filterDevice" 
        placeholder="Filter by device ID..."
        class="filter-input"
        @keyup.enter="applyFilters"
      />
      <select v-model="filterSeverity" class="filter-select" @change="applyFilters">
        <option value="">All Severities</option>
        <option value="high">High</option>
        <option value="medium">Medium</option>
        <option value="low">Low</option>
      </select>
    </div>

    <div v-if="error" class="error-banner">
      ❌ Error: {{ error }}
    </div>

    <div v-if="anomalies.length === 0 && !loading" class="empty-state">
      <div class="empty-icon">✨</div>
      <h3>No Anomalies Found</h3>
      <p>System is running smoothly. ML model is monitoring all sensor data.</p>
    </div>

    <div v-else class="anomaly-grid">
      <AnomalyCard 
        v-for="anomaly in anomalies" 
        :key="anomaly.id"
        :anomaly="anomaly"
      />
    </div>
  </div>
</template>

<style scoped>
.anomaly-dashboard {
  max-width: 1400px;
  margin: 0 auto;
  padding: 2rem;
}

.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
}

.dashboard-header h1 {
  font-size: 2rem;
  font-weight: 700;
  margin: 0;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.refresh-btn {
  padding: 0.75rem 1.5rem;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.refresh-btn:hover:not(:disabled) {
  background: #5a67d8;
  transform: translateY(-1px);
}

.refresh-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.filters {
  display: flex;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.filter-input,
.filter-select {
  padding: 0.75rem 1rem;
  border: 2px solid #e5e7eb;
  border-radius: 8px;
  font-size: 1rem;
  transition: border-color 0.2s;
}

.filter-input {
  flex: 1;
}

.filter-input:focus,
.filter-select:focus {
  outline: none;
  border-color: #667eea;
}

.error-banner {
  background: #fee2e2;
  color: #991b1b;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
  border-left: 4px solid #dc2626;
}

.empty-state {
  text-align: center;
  padding: 4rem 2rem;
  background: #f9fafb;
  border-radius: 12px;
}

.empty-icon {
  font-size: 4rem;
  margin-bottom: 1rem;
}

.empty-state h3 {
  font-size: 1.5rem;
  color: #374151;
  margin-bottom: 0.5rem;
}

.empty-state p {
  color: #6b7280;
  font-size: 1rem;
}

.anomaly-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
  gap: 1.5rem;
}

@media (max-width: 768px) {
  .anomaly-grid {
    grid-template-columns: 1fr;
  }
  
  .filters {
    flex-direction: column;
  }
}
</style>
