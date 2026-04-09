<script setup>
import { useRouter } from 'vue-router'

const props = defineProps({ task: Object })
const emit = defineEmits(['statusChange'])
const router = useRouter()

function timeAgo(dateStr) {
  if (!dateStr) return ''
  const diff = Date.now() - new Date(dateStr).getTime()
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins}m ago`
  const hrs = Math.floor(mins / 60)
  if (hrs < 24) return `${hrs}h ago`
  return `${Math.floor(hrs / 24)}d ago`
}

const statusActions = {
  active: [{ label: 'Pause', value: 'paused' }, { label: 'Done', value: 'done' }],
  paused: [{ label: 'Resume', value: 'active' }, { label: 'Done', value: 'done' }],
  done: [{ label: 'Reopen', value: 'active' }, { label: 'Archive', value: 'archived' }],
}
</script>

<template>
  <div class="task-card" @click="router.push(`/task/${task.id}`)">
    <div class="card-header">
      <div class="card-title">
        <span class="badge" :class="task.status">{{ task.status }}</span>
        <strong>{{ task.name }}</strong>
      </div>
      <div class="card-badges">
        <span class="badge" :class="task.priority">{{ task.priority }}</span>
        <span class="badge" :class="task.type">{{ task.type === 'long_term' ? 'Long-term' : 'Temp' }}</span>
      </div>
    </div>
    <div class="card-meta">
      <span class="dir" :title="task.directory">{{ task.directory }}</span>
    </div>
    <div class="card-footer">
      <span class="todo-progress" v-if="task.todo_total > 0">
        TODO: {{ task.todo_done }}/{{ task.todo_total }}
        <span class="progress-bar">
          <span class="progress-fill" :style="{ width: (task.todo_done / task.todo_total * 100) + '%' }"></span>
        </span>
      </span>
      <span class="last-activity" v-if="task.latest_log">
        {{ timeAgo(task.latest_log.timestamp) }}
      </span>
      <div class="card-actions" @click.stop>
        <button
          v-for="action in (statusActions[task.status] || [])"
          :key="action.value"
          class="small"
          @click="emit('statusChange', action.value)"
        >{{ action.label }}</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.task-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 14px 16px;
  cursor: pointer;
  transition: border-color 0.15s;
}
.task-card:hover { border-color: var(--accent); }
.card-header {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 6px;
}
.card-title { display: flex; align-items: center; gap: 8px; font-size: 14px; }
.card-badges { display: flex; gap: 6px; }
.card-meta { font-size: 12px; color: var(--text-muted); margin-bottom: 8px; }
.dir {
  max-width: 400px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  display: inline-block;
}
.card-footer {
  display: flex; align-items: center; gap: 12px; font-size: 12px; color: var(--text-secondary);
}
.todo-progress { display: flex; align-items: center; gap: 6px; }
.progress-bar {
  display: inline-block; width: 60px; height: 4px;
  background: var(--bg-primary); border-radius: 2px; overflow: hidden;
}
.progress-fill { display: block; height: 100%; background: var(--green); border-radius: 2px; }
.last-activity { color: var(--text-muted); }
.card-actions { margin-left: auto; display: flex; gap: 4px; }
</style>
