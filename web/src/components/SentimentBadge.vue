<script setup lang="ts">
import { computed } from 'vue';
import { getSentimentColor, getSentimentEmoji } from '../utils/sentiment';

const props = defineProps<{
  label: 'POSITIVE' | 'NEGATIVE' | 'NEUTRAL';
  score: number;
}>();

const color = computed(() => getSentimentColor(props.label));
const emoji = computed(() => getSentimentEmoji(props.label));
const percentage = computed(() => (props.score * 100).toFixed(0));
</script>

<template>
  <div class="sentiment-badge" :style="{ borderColor: color }">
    <span class="emoji">{{ emoji }}</span>
    <span class="label" :style="{ color }">{{ label }}</span>
    <span class="score">{{ percentage }}%</span>
  </div>
</template>

<style scoped>
.sentiment-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 1rem;
  border: 2px solid;
  border-radius: 20px;
  background: white;
  font-size: 0.875rem;
}

.emoji {
  font-size: 1.25rem;
}

.label {
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.score {
  color: #6b7280;
  font-weight: 500;
}
</style>
