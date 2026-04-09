<script setup>
import { ref } from 'vue'
import { reminderApi } from '../api.js'

const props = defineProps({
  taskId: String,
  reminders: Array,
})
const emit = defineEmits(['updated'])

const showForm = ref(false)
const form = ref({ message: '', date: '', time: '' })

async function addReminder() {
  if (!form.value.message || !form.value.date || !form.value.time) return
  const remind_at = `${form.value.date}T${form.value.time}:00`
  await reminderApi.create(props.taskId, {
    message: form.value.message,
    remind_at,
  })
  form.value = { message: '', date: '', time: '' }
  showForm.value = false
  emit('updated')
}

async function deleteReminder(id) {
  await reminderApi.delete(id)
  emit('updated')
}

function formatRemindAt(dateStr) {
  const d = new Date(dateStr)
  return d.toLocaleString('en-US', {
    month: 'short', day: 'numeric',
    hour: '2-digit', minute: '2-digit', hour12: false,
  })
}
</script>

<template>
  <div class="reminder-section">
    <div class="reminder-header">
      <h4>Reminders</h4>
      <button class="small" @click="showForm = !showForm">{{ showForm ? 'Cancel' : '+ Add' }}</button>
    </div>

    <div v-if="showForm" class="reminder-form">
      <input v-model="form.message" placeholder="Reminder message..." />
      <div class="row">
        <input type="date" v-model="form.date" />
        <input type="time" v-model="form.time" />
      </div>
      <button class="small primary" @click="addReminder" :disabled="!form.message || !form.date || !form.time">
        Set Reminder
      </button>
    </div>

    <div v-if="reminders && reminders.length > 0" class="reminder-list">
      <div v-for="r in reminders" :key="r.id" class="reminder-item" :class="{ fired: r.fired }">
        <span class="r-icon">{{ r.fired ? '✓' : '⏰' }}</span>
        <span class="r-time">{{ formatRemindAt(r.remind_at) }}</span>
        <span class="r-msg">{{ r.message }}</span>
        <button class="small danger" @click="deleteReminder(r.id)">×</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.reminder-section { margin-top: 20px; }
.reminder-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.reminder-header h4 { font-size: 14px; color: var(--text-secondary); }

.reminder-form {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 12px;
  display: flex; flex-direction: column; gap: 8px;
  margin-bottom: 8px;
}
.row { display: flex; gap: 8px; }
.row input { flex: 1; }

.reminder-list {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
}
.reminder-item {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 14px; font-size: 13px;
  border-bottom: 1px solid var(--border);
}
.reminder-item:last-child { border-bottom: none; }
.reminder-item.fired { opacity: 0.5; }
.r-icon { font-size: 14px; }
.r-time { font-size: 11px; color: var(--text-muted); min-width: 100px; }
.r-msg { flex: 1; }
</style>
