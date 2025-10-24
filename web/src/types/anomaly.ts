export interface Anomaly {
  id: string;
  device_id: string;
  ts: string;
  anomaly_score: number;
  features: {
    temperature: number;
    humidity: number;
    pressure: number;
  };
  severity: 'low' | 'medium' | 'high';
  sentiment_label: 'POSITIVE' | 'NEGATIVE' | 'NEUTRAL';
  sentiment_score: number;
}

export interface AnomalyStats {
  total_anomalies: number;
  affected_devices: number;
  avg_score: number;
  first_detected: string | null;
  last_detected: string | null;
}

export interface Reading {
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
