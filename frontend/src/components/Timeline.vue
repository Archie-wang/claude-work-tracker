<script setup>
const props = defineProps({
  logs: Array,
  title: { type: String, default: 'Activity Timeline' },
})
const emit = defineEmits(['refresh'])

const typeIcons = {
  git_commit: 'G',
  manual_note: 'N',
  status_change: 'S',
  file_change: 'F',
}

function formatTime(dateStr) {
  const d = new Date(dateStr)
  const now = new Date()
  const diffDays = Math.floor((now - d) / 86400000)
  const time = d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: false })
  if (diffDays === 0) return time
  if (diffDays === 1) return `Yesterday ${time}`
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) + ' ' + time
}
</script>

<template>
  <div class="timeline-section">
    <div class="timeline-header">
      <h4>{{ title }}</h4>
      <button class="small" @click="emit('refresh')">Refresh</button>
    </div>
    <div v-if="!logs || logs.length === 0" class="timeline-empty">No activity yet.</div>
    <div v-else class="timeline-list">
      <div v-for="log in logs" :key="log.id" class="timeline-item">
        <span class="tl-icon" :class="log.type">{{ typeIcons[log.type] || '?' }}</span>
        <span class="tl-time">{{ formatTime(log.timestamp) }}</span>
        <span class="tl-content">{{ log.content }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.timeline-section { margin-top: 24px; }
.timeline-header {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 10px;
}
.timeline-header h4 { font-size: 14px; color: var(--text-secondary); }
.timeline-empty { font-size: 13px; color: var(--text-muted); padding: 12px 0; }
.timeline-list {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  max-height: 300px;
  overflow-y: auto;
}
.timeline-item {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 14px;
  font-size: 13px;
  border-bottom: 1px solid var(--border);
}
.timeline-item:last-child { border-bottom: none; }
.tl-icon {
  width: 22px; height: 22px;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 10px; font-weight: 700; flex-shrink: 0;
}
.tl-icon.git_commit { background: rgba(34,197,94,0.15); color: var(--green); }
.tl-icon.manual_note { background: rgba(59,130,246,0.15); color: var(--blue); }
.tl-icon.status_change { background: rgba(245,158,11,0.15); color: var(--orange); }
.tl-icon.file_change { background: rgba(100,108,255,0.15); color: var(--accent); }
.tl-time { font-size: 11px; color: var(--text-muted); white-space: nowrap; min-width: 80px; }
.tl-content { color: var(--text-primary); }
</style>
