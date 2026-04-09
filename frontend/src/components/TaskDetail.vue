<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { taskApi, todoApi, logApi, reminderApi } from '../api.js'
import TodoList from './TodoList.vue'
import Timeline from './Timeline.vue'
import ReminderPanel from './ReminderPanel.vue'

const props = defineProps({ id: String })
const router = useRouter()
const task = ref(null)
const loading = ref(true)
const editing = ref(false)
const editForm = ref({})
const noteText = ref('')

async function fetchTask() {
  loading.value = true
  try {
    const { data } = await taskApi.get(props.id)
    task.value = data
  } finally {
    loading.value = false
  }
}

onMounted(fetchTask)

function startEdit() {
  editForm.value = {
    name: task.value.name,
    directory: task.value.directory,
    description: task.value.description,
    priority: task.value.priority,
    type: task.value.type,
    tags: task.value.tags,
  }
  editing.value = true
}

async function saveEdit() {
  await taskApi.update(props.id, editForm.value)
  editing.value = false
  await fetchTask()
}

async function changeStatus(status) {
  await taskApi.update(props.id, { status })
  await fetchTask()
}

async function deleteTask() {
  if (!confirm('Delete this task?')) return
  await taskApi.delete(props.id)
  router.push('/')
}

async function addNote() {
  if (!noteText.value.trim()) return
  await logApi.addNote(props.id, noteText.value.trim())
  noteText.value = ''
  await fetchTask()
}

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
</script>

<template>
  <div v-if="loading" style="padding:40px; text-align:center; color:var(--text-secondary)">Loading...</div>
  <div v-else-if="!task" style="padding:40px; text-align:center; color:var(--text-secondary)">Task not found.</div>
  <div v-else class="detail">
    <!-- Header -->
    <div class="detail-header">
      <button class="small" @click="router.push('/')">← Back</button>
      <div style="flex:1"></div>
      <button class="small" @click="startEdit" v-if="!editing">Edit</button>
      <button class="small danger" @click="deleteTask">Delete</button>
    </div>

    <!-- Edit Mode -->
    <div v-if="editing" class="edit-form">
      <label>Name <input v-model="editForm.name" /></label>
      <label>Directory <input v-model="editForm.directory" /></label>
      <label>Description <textarea v-model="editForm.description" /></label>
      <div class="row">
        <label>Priority
          <select v-model="editForm.priority">
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </label>
        <label>Type
          <select v-model="editForm.type">
            <option value="long_term">Long-term</option>
            <option value="temporary">Temporary</option>
          </select>
        </label>
      </div>
      <label>Tags <input v-model="editForm.tags" /></label>
      <div style="display:flex; gap:8px; justify-content:flex-end;">
        <button @click="editing = false">Cancel</button>
        <button class="primary" @click="saveEdit">Save</button>
      </div>
    </div>

    <!-- Info -->
    <div v-else class="detail-info">
      <h2>{{ task.name }}</h2>
      <div class="info-row">
        <span class="badge" :class="task.status">{{ task.status }}</span>
        <span class="badge" :class="task.priority">{{ task.priority }}</span>
        <span class="badge" :class="task.type">{{ task.type === 'long_term' ? 'Long-term' : 'Temporary' }}</span>
        <span v-if="task.tags" class="tags">{{ task.tags }}</span>
      </div>
      <div class="info-meta">
        <span>Directory: <code>{{ task.directory }}</code></span>
        <span>Created: {{ new Date(task.created_at).toLocaleDateString() }}</span>
        <span>Last activity: {{ timeAgo(task.updated_at) }}</span>
      </div>
      <p v-if="task.description" class="description">{{ task.description }}</p>
      <div class="status-actions">
        <button v-if="task.status === 'active'" class="small" @click="changeStatus('paused')">Pause</button>
        <button v-if="task.status === 'active'" class="small primary" @click="changeStatus('done')">Mark Done</button>
        <button v-if="task.status === 'paused'" class="small primary" @click="changeStatus('active')">Resume</button>
        <button v-if="task.status === 'paused'" class="small" @click="changeStatus('done')">Mark Done</button>
        <button v-if="task.status === 'done'" class="small" @click="changeStatus('active')">Reopen</button>
        <button v-if="task.status === 'done'" class="small" @click="changeStatus('archived')">Archive</button>
      </div>
    </div>

    <!-- TODO Section -->
    <TodoList :task-id="task.id" :todos="task.todos" @updated="fetchTask" />

    <!-- Notes -->
    <div class="notes-section">
      <h4>Notes</h4>
      <div class="note-input">
        <input v-model="noteText" placeholder="Add a note..." @keyup.enter="addNote" />
        <button class="small" @click="addNote" :disabled="!noteText.trim()">Add</button>
      </div>
    </div>

    <!-- Reminders -->
    <ReminderPanel :task-id="task.id" :reminders="task.reminders" @updated="fetchTask" />

    <!-- Timeline -->
    <Timeline :logs="task.logs" title="Activity Timeline" @refresh="fetchTask" />
  </div>
</template>

<style scoped>
.detail { margin-top: 20px; max-width: 800px; }
.detail-header {
  display: flex; align-items: center; gap: 8px;
  margin-bottom: 16px;
}
.detail-info h2 { font-size: 22px; margin-bottom: 10px; }
.info-row { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.tags { font-size: 12px; color: var(--text-muted); }
.info-meta {
  display: flex; gap: 16px; font-size: 12px; color: var(--text-secondary);
  margin-bottom: 10px;
}
.info-meta code { background: var(--bg-card); padding: 1px 6px; border-radius: 4px; font-size: 11px; }
.description { color: var(--text-secondary); font-size: 14px; margin-bottom: 12px; }
.status-actions { display: flex; gap: 8px; margin-bottom: 20px; }

.edit-form {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 20px;
  display: flex; flex-direction: column; gap: 12px;
  margin-bottom: 20px;
}
.edit-form label { display: flex; flex-direction: column; gap: 4px; font-size: 13px; color: var(--text-secondary); }
.row { display: flex; gap: 12px; }
.row label { flex: 1; }

.notes-section { margin-top: 20px; }
.notes-section h4 { font-size: 14px; color: var(--text-secondary); margin-bottom: 8px; }
.note-input { display: flex; gap: 8px; }
.note-input input { flex: 1; }
</style>
