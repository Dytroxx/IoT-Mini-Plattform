<script setup lang="ts">
import { ref, onMounted } from 'vue'
const readings = ref<any[]>([])
const device = ref('sim-001')
const cmd = ref('led_on')

async function load() {
  const res = await fetch('/api/readings?limit=50')
  readings.value = await res.json()
}
async function send() {
  await fetch(`/command/${device.value}/${cmd.value}`, { method: 'POST' })
  alert('Gesendet')
}
onMounted(load)
</script>

<template>
  <main style="max-width: 800px; margin: 2rem auto; font-family: ui-sans-serif;">
    <h1 style="font-size: 1.5rem; font-weight: 700;">IoT Dashboard</h1>
    <button @click="load">Refresh</button>
    <table style="margin-top:1rem; width:100%; border-collapse: collapse;">
      <thead><tr><th>Device</th><th>TS</th><th>Temp</th><th>Hum</th><th>Status</th></tr></thead>
      <tbody>
        <tr v-for="r in readings" :key="r.device_id + r.ts">
          <td>{{ r.device_id }}</td>
          <td>{{ r.ts }}</td>
          <td>{{ Number(r.temperature).toFixed(2) }}</td>
          <td>{{ Number(r.humidity).toFixed(2) }}</td>
          <td>{{ r.status }}</td>
        </tr>
      </tbody>
    </table>

    <section style="margin-top:1.5rem">
      <h2 style="font-weight:600;">Kommandos</h2>
      <div style="display:flex; gap:.5rem; align-items:center;">
        <input v-model="device" placeholder="device_id"/>
        <select v-model="cmd"><option>led_on</option><option>led_off</option></select>
        <button @click="send">Senden</button>
      </div>
    </section>
  </main>
</template>