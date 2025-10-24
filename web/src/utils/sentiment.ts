export function getSentimentColor(label: string): string {
  switch (label) {
    case 'POSITIVE':
      return '#10b981'; // green-500
    case 'NEGATIVE':
      return '#ef4444'; // red-500
    case 'NEUTRAL':
      return '#f59e0b'; // amber-500
    default:
      return '#6b7280'; // gray-500
  }
}

export function getSentimentEmoji(label: string): string {
  switch (label) {
    case 'POSITIVE':
      return '✅';
    case 'NEGATIVE':
      return '🚨';
    case 'NEUTRAL':
      return '⚠️';
    default:
      return '❓';
  }
}

export function getSeverityColor(severity: string): string {
  switch (severity) {
    case 'high':
      return '#dc2626'; // red-600
    case 'medium':
      return '#f59e0b'; // amber-500
    case 'low':
      return '#3b82f6'; // blue-500
    default:
      return '#6b7280'; // gray-500
  }
}

export function formatAnomalyScore(score: number): string {
  return score.toFixed(3);
}
