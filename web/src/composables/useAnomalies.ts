import { ref, onMounted, onUnmounted } from 'vue';
import type { Anomaly, AnomalyStats } from '../types/anomaly';

export function useAnomalies(autoRefresh = true, intervalMs = 5000) {
  const anomalies = ref<Anomaly[]>([]);
  const stats = ref<AnomalyStats | null>(null);
  const loading = ref(false);
  const error = ref<string | null>(null);
  let refreshInterval: number | null = null;

  async function fetchAnomalies(deviceId?: string, severity?: string) {
    loading.value = true;
    error.value = null;

    try {
      const params = new URLSearchParams({ limit: '50' });
      if (deviceId) params.append('device_id', deviceId);
      if (severity) params.append('severity', severity);

      const response = await fetch(`/api/anomalies?${params}`);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      anomalies.value = await response.json();
    } catch (e) {
      error.value = e instanceof Error ? e.message : 'Unknown error';
      console.error('Failed to fetch anomalies:', e);
    } finally {
      loading.value = false;
    }
  }

  async function fetchStats() {
    try {
      const response = await fetch('/api/anomalies/stats');
      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      stats.value = await response.json();
    } catch (e) {
      console.error('Failed to fetch stats:', e);
    }
  }

  async function refresh() {
    await Promise.all([fetchAnomalies(), fetchStats()]);
  }

  onMounted(() => {
    refresh();
    
    if (autoRefresh) {
      refreshInterval = window.setInterval(refresh, intervalMs);
    }
  });

  onUnmounted(() => {
    if (refreshInterval) {
      clearInterval(refreshInterval);
    }
  });

  return {
    anomalies,
    stats,
    loading,
    error,
    fetchAnomalies,
    fetchStats,
    refresh
  };
}
