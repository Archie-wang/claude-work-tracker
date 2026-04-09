<script setup>
const props = defineProps({
  counts: Object,
})
const emit = defineEmits(['filter', 'clear'])
</script>

<template>
  <aside class="sidebar">
    <div class="sidebar-section">
      <div class="sidebar-item" @click="emit('clear')">
        <span>All Tasks</span>
        <span class="count">{{ counts.total }}</span>
      </div>
      <div class="sidebar-item" @click="emit('filter', 'status', 'active')">
        <span>Active</span>
        <span class="count green">{{ counts.active }}</span>
      </div>
      <div class="sidebar-item" @click="emit('filter', 'status', 'paused')">
        <span>Paused</span>
        <span class="count orange">{{ counts.paused }}</span>
      </div>
      <div class="sidebar-item" @click="emit('filter', 'status', 'done')">
        <span>Done</span>
        <span class="count blue">{{ counts.done }}</span>
      </div>
    </div>
    <div class="sidebar-section">
      <div class="sidebar-label">Priority</div>
      <div class="sidebar-item" @click="emit('filter', 'priority', 'high')">
        <span>High</span>
      </div>
      <div class="sidebar-item" @click="emit('filter', 'priority', 'medium')">
        <span>Medium</span>
      </div>
      <div class="sidebar-item" @click="emit('filter', 'priority', 'low')">
        <span>Low</span>
      </div>
    </div>
    <div class="sidebar-section">
      <div class="sidebar-label">Type</div>
      <div class="sidebar-item" @click="emit('filter', 'type', 'long_term')">
        <span>Long-term</span>
      </div>
      <div class="sidebar-item" @click="emit('filter', 'type', 'temporary')">
        <span>Temporary</span>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  width: 180px;
  flex-shrink: 0;
}
.sidebar-section {
  margin-bottom: 16px;
}
.sidebar-label {
  font-size: 11px;
  text-transform: uppercase;
  color: var(--text-muted);
  padding: 4px 10px;
  letter-spacing: 0.5px;
}
.sidebar-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 7px 10px;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
  color: var(--text-secondary);
  transition: all 0.1s;
}
.sidebar-item:hover { background: var(--bg-hover); color: var(--text-primary); }
.count { font-size: 12px; font-weight: 600; }
.count.green { color: var(--green); }
.count.orange { color: var(--orange); }
.count.blue { color: var(--accent); }
</style>
