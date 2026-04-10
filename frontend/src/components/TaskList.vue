<script setup>
import { onMounted, computed, ref } from 'vue'
import { useTaskStore } from '../stores/taskStore.js'
import { taskApi, todoApi, claudeApi } from '../api.js'

const store = useTaskStore()

// Claude sessions matched to task directories
const sessions = ref([])

// Expanded task + todos
const expandedId = ref(null)
const taskDetail = ref(null)
const newTodoText = ref('')

onMounted(() => {
  // Migrate old watch list format (parent dir entries without `name`) → clear them
  const watchList = JSON.parse(localStorage.getItem('cc-tracker-watch') || '[]')
  const cleaned = watchList.filter(w => w.name)
  if (cleaned.length !== watchList.length) {
    localStorage.setItem('cc-tracker-watch', JSON.stringify(cleaned))
  }

  store.fetchTasks()
  fetchSessions()
  autoScanWatchedDirs()
  setInterval(fetchSessions, 2000)
  setInterval(autoScanWatchedDirs, 2000)
})

async function fetchSessions() {
  try {
    const { data } = await claudeApi.sessions()
    sessions.value = data
  } catch (e) {
    console.error(e)
  }
}

async function autoScanWatchedDirs() {
  const watchList = JSON.parse(localStorage.getItem('cc-tracker-watch') || '[]')
  if (!watchList.length) return
  // Only recreate tasks whose specific directory is watched but no longer in the task list
  const existingDirs = new Set(store.tasks.map(t => t.directory))
  const toCreate = watchList.filter(w => !existingDirs.has(w.directory))
  if (!toCreate.length) return
  await taskApi.batchCreate({
    tasks: toCreate.map(w => ({
      name: w.name || w.directory.split('/').filter(Boolean).pop(),
      directory: w.directory,
      priority: w.priority,
    }))
  })
  await store.fetchTasks()
}

function getSession(task) {
  // Exact match first
  const exact = sessions.value.find(s => s.project_dir === task.directory)
  if (exact) return exact
  // Session is a subdirectory of task (e.g. monorepo)
  return sessions.value.find(s => s.project_dir.startsWith(task.directory + '/'))
}

const highTasks = computed(() =>
  store.tasks
    .filter(t => t.priority === 'high' && t.status !== 'archived' && !t.hidden)
    .sort((a, b) => statusOrder(a.status) - statusOrder(b.status))
)

const lowTasks = computed(() =>
  store.tasks
    .filter(t => t.priority !== 'high' && t.status !== 'archived' && !t.hidden)
    .sort((a, b) => statusOrder(a.status) - statusOrder(b.status))
)

function statusOrder(s) {
  if (s === 'active') return 0
  if (s === 'paused') return 1
  if (s === 'done') return 2
  return 3
}

const totalTasks = computed(() => store.tasks.filter(t => t.status !== 'archived').length)
const activeTasks = computed(() => store.tasks.filter(t => t.status === 'active').length)
const doneTasks = computed(() => store.tasks.filter(t => t.status === 'done').length)
const todayTasks = computed(() => {
  const today = new Date().toISOString().slice(0, 10)
  return store.tasks.filter(t => t.created_at && t.created_at.slice(0, 10) === today).length
})

// Task detail / expand
async function toggleTask(taskId) {
  if (expandedId.value === taskId) {
    expandedId.value = null
    taskDetail.value = null
    return
  }
  expandedId.value = taskId
  newTodoText.value = ''
  try {
    const { data } = await taskApi.get(taskId)
    taskDetail.value = data
  } catch (e) {
    console.error(e)
  }
}

async function refreshDetail() {
  if (!expandedId.value) return
  const { data } = await taskApi.get(expandedId.value)
  taskDetail.value = data
}

function progressPct(task) {
  if (!task.todo_total) return 0
  return Math.round(task.todo_done / task.todo_total * 100)
}

function statusLabel(status) {
  if (status === 'active') return 'Running'
  if (status === 'paused') return 'Paused'
  if (status === 'done') return 'Done'
  return status
}

function dateStr(d) {
  if (!d) return ''
  return d.slice(0, 10)
}

// Todo CRUD
async function addTodo() {
  const text = newTodoText.value.trim()
  if (!text || !expandedId.value) return
  await todoApi.create(expandedId.value, { content: text })
  newTodoText.value = ''
  await refreshDetail()
  await store.fetchTasks()
}

async function toggleTodo(todo) {
  await todoApi.update(todo.id, { done: !todo.done })
  await refreshDetail()
  await store.fetchTasks()
}

async function deleteTodo(todo) {
  await todoApi.delete(todo.id)
  await refreshDetail()
  await store.fetchTasks()
}

async function clearDoneTodos() {
  if (!taskDetail.value) return
  const doneTodos = taskDetail.value.todos.filter(t => t.done)
  for (const t of doneTodos) {
    await todoApi.delete(t.id)
  }
  await refreshDetail()
  await store.fetchTasks()
}

// Status actions
async function setStatus(taskId, status) {
  const task = store.tasks.find(t => t.id === taskId)
  await store.updateTask(taskId, { status })
  if (status === 'done' && task && task.priority === 'high') {
    notifyDone(task.name)
  }
}

function notifyDone(name) {
  if (!('Notification' in window)) return
  if (Notification.permission === 'granted') {
    new Notification('High Priority Task Done', { body: name, icon: '✅' })
  } else if (Notification.permission !== 'denied') {
    Notification.requestPermission().then(p => {
      if (p === 'granted') new Notification('High Priority Task Done', { body: name, icon: '✅' })
    })
  }
}

async function deleteTask(taskId) {
  const task = store.tasks.find(t => t.id === taskId)
  await store.deleteTask(taskId)
  // Remove from watch list so it doesn't get recreated
  if (task) {
    const watchList = JSON.parse(localStorage.getItem('cc-tracker-watch') || '[]')
    localStorage.setItem('cc-tracker-watch', JSON.stringify(
      watchList.filter(w => w.directory !== task.directory)
    ))
  }
  if (expandedId.value === taskId) {
    expandedId.value = null
    taskDetail.value = null
  }
}

async function hideTask(taskId) {
  await store.updateTask(taskId, { hidden: true })
  if (expandedId.value === taskId) {
    expandedId.value = null
    taskDetail.value = null
  }
}

// Inline name editing
const editingNameId = ref(null)
const editingNameVal = ref('')

function startEditName(task, event) {
  event.stopPropagation()
  editingNameId.value = task.id
  editingNameVal.value = task.name
}

async function saveEditName(taskId) {
  const name = editingNameVal.value.trim()
  if (name && name !== store.tasks.find(t => t.id === taskId)?.name) {
    await store.updateTask(taskId, { name })
  }
  editingNameId.value = null
}

function cancelEditName() {
  editingNameId.value = null
}

// Drag & drop between columns
const draggingId = ref(null)
const dragOverColumn = ref(null)

function onDragStart(task, event) {
  draggingId.value = task.id
  event.dataTransfer.effectAllowed = 'move'
  event.dataTransfer.setData('text/plain', task.id)
}

function onDragEnd() {
  draggingId.value = null
  dragOverColumn.value = null
}

function onColumnDragOver(col, event) {
  event.preventDefault()
  event.dataTransfer.dropEffect = 'move'
  dragOverColumn.value = col
}

function onColumnDragLeave(col) {
  if (dragOverColumn.value === col) dragOverColumn.value = null
}

async function onColumnDrop(targetPriority, event) {
  event.preventDefault()
  dragOverColumn.value = null
  const taskId = draggingId.value || event.dataTransfer.getData('text/plain')
  draggingId.value = null
  if (!taskId) return
  const task = store.tasks.find(t => t.id === taskId)
  if (!task || task.priority === targetPriority) return
  await store.updateTask(taskId, { priority: targetPriority })
}

// Check if a Claude session's task is truly complete
function isSessionComplete(task) {
  const s = getSession(task)
  if (!s) return false
  // Process has stopped entirely = definitely done
  if (s.output_status === 'stopped') return true
  // Plan mode: all tasks completed
  if (s.total_tasks > 0 && s.completed_tasks === s.total_tasks) return true
  return false
}

// Check if Claude session is waiting for user decision
function isSessionWaiting(task) {
  const s = getSession(task)
  if (!s) return false
  return s.output_status === 'waiting'
}

// Smart open: focus terminal if Claude is running, otherwise open detected editor
async function smartOpen(task, event) {
  event.stopPropagation()
  const s = getSession(task)
  if (s?.is_running && s?.pid) {
    try {
      await claudeApi.focusTerminal(s.session_id)
    } catch (e) {
      // fallback to editor if terminal focus fails
      await claudeApi.openEditor(task.directory)
    }
  } else {
    try {
      await claudeApi.openEditor(task.directory)
    } catch (e) {
      alert('Failed: ' + (e.response?.data?.detail || e.message))
    }
  }
}
</script>

<template>
  <div class="page">
    <!-- Stats -->
    <div class="stats-row">
      <div class="stat-card">
        <div class="stat-info">
          <span class="stat-label">Total</span>
          <span class="stat-num">{{ totalTasks }}</span>
        </div>
        <div class="stat-icon si-blue">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-info">
          <span class="stat-label">Running</span>
          <span class="stat-num green glitch" :class="{ active: activeTasks > 0 }">{{ activeTasks }}</span>
        </div>
        <div class="stat-icon si-green glitch" :class="{ active: activeTasks > 0 }">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-info">
          <span class="stat-label">Done</span>
          <span class="stat-num accent glitch" :class="{ active: doneTasks > 0 }">{{ doneTasks }}</span>
        </div>
        <div class="stat-icon si-accent glitch" :class="{ active: doneTasks > 0 }">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-info">
          <span class="stat-label">Today</span>
          <span class="stat-num orange">{{ todayTasks }}</span>
        </div>
        <div class="stat-icon si-orange">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
        </div>
      </div>
    </div>

    <!-- Two columns -->
    <div class="columns">
      <!-- High Priority -->
      <div
        class="column"
        :class="{ 'drag-over': dragOverColumn === 'high' }"
        @dragover="onColumnDragOver('high', $event)"
        @dragleave="onColumnDragLeave('high')"
        @drop="onColumnDrop('high', $event)"
      >
        <div class="col-header">
          <span class="col-dot high"></span>
          <span class="col-title high">High Priority</span>
          <span class="col-count">({{ highTasks.length }})</span>
        </div>
        <div class="col-body">
          <div v-if="highTasks.length === 0" class="col-empty">No high priority tasks</div>
          <div
            v-for="task in highTasks"
            :key="task.id"
            class="task-card"
            :class="{ dragging: draggingId === task.id, 'claude-done': isSessionComplete(task), 'claude-waiting': isSessionWaiting(task) }"
            draggable="true"
            @dragstart="onDragStart(task, $event)"
            @dragend="onDragEnd"
            @click="toggleTask(task.id)"
            @dblclick.stop="smartOpen(task, $event)"
          >
            <div class="tc-top">
              <input
                v-if="editingNameId === task.id"
                class="tc-name-input"
                v-model="editingNameVal"
                @keyup.enter="saveEditName(task.id)"
                @keyup.escape="cancelEditName"
                @blur="saveEditName(task.id)"
                @click.stop
                autofocus
              />
              <span v-else class="tc-name" @click.stop="startEditName(task, $event)" title="Click to rename">{{ task.name }}</span>
              <div class="tc-top-btns" @click.stop>
                <button class="tc-icon-btn tc-open-btn" @click="smartOpen(task, $event)"
                  :title="getSession(task)?.is_running ? 'Focus terminal' : 'Open in editor'">
                  <svg v-if="getSession(task)?.is_running" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
                  <svg v-else width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
                </button>
                <button class="tc-icon-btn tc-hide-btn" @click="hideTask(task.id)" title="Hide task">
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                </button>
                <button class="tc-icon-btn tc-del-btn" @click="deleteTask(task.id)" title="Delete task">
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                </button>
              </div>
            </div>

            <!-- Claude session progress -->
            <div v-if="getSession(task)" class="tc-claude">
              <div class="tc-claude-dot" :class="getSession(task).output_status"></div>
              <span class="tc-claude-label">Claude</span>
              <template v-if="getSession(task).total_tasks > 0">
                <span class="tc-claude-steps">{{ getSession(task).completed_tasks }}/{{ getSession(task).total_tasks }} steps</span>
                <span class="tc-claude-bar">
                  <span class="tc-claude-fill" :style="{ width: (getSession(task).total_tasks ? getSession(task).completed_tasks / getSession(task).total_tasks * 100 : 0) + '%' }"></span>
                </span>
              </template>
              <span class="tc-claude-status" :class="getSession(task).output_status">
                {{ getSession(task).output_status === 'running' ? 'outputting...' : getSession(task).output_status === 'waiting' ? 'waiting for you...' : getSession(task).output_status === 'idle' ? 'idle' : 'stopped' }}
              </span>
            </div>

            <div class="tc-progress">
              <div class="tc-prog-labels">
                <span>Progress</span>
                <span class="tc-pct">{{ progressPct(task) }}%</span>
              </div>
              <div class="tc-prog-track">
                <div class="tc-prog-fill" :style="{ width: progressPct(task) + '%' }"></div>
              </div>
            </div>
            <div class="tc-status-row">
              <span class="tc-badge" :class="task.status">{{ statusLabel(task.status) }}</span>
              <div class="tc-actions" @click.stop>
                <button v-if="task.status==='active'" class="act-btn" @click="setStatus(task.id,'done')">Done</button>
                <button v-if="task.status==='active'" class="act-btn" @click="setStatus(task.id,'paused')">Pause</button>
                <button v-if="task.status==='paused'" class="act-btn" @click="setStatus(task.id,'active')">Resume</button>
                <button v-if="task.status==='done'" class="act-btn" @click="setStatus(task.id,'active')">Reopen</button>
              </div>
            </div>
            <div class="tc-footer">
              <span class="tc-dir" :title="task.directory">
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align:-1px;margin-right:2px"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>
                {{ dateStr(task.created_at) }}
              </span>
              <span class="tc-todo-count">
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align:-1px;margin-right:2px"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>
                {{ task.todo_done }}/{{ task.todo_total }} todos
              </span>
            </div>

            <!-- Expanded todos -->
            <div v-if="expandedId === task.id && taskDetail" class="tc-expand" @click.stop>
              <div class="td-header">
                <span>Todos</span>
                <span class="td-stat">{{ taskDetail.todos.filter(t=>t.done).length }} done</span>
                <span v-if="taskDetail.todos.filter(t=>t.done).length" class="td-clear" @click="clearDoneTodos">Clear</span>
              </div>
              <div class="td-input-row">
                <input v-model="newTodoText" placeholder="Add a todo..." @keyup.enter="addTodo" />
                <button class="td-add" @click="addTodo">+</button>
              </div>
              <div v-for="(todo, idx) in taskDetail.todos" :key="todo.id" class="td-item" :class="{done:todo.done}">
                <label class="td-check" @click.stop>
                  <input type="checkbox" :checked="todo.done" @change="toggleTodo(todo)" />
                  <span class="td-circle"></span>
                </label>
                <span class="td-text">{{ idx+1 }}. {{ todo.content }}</span>
                <button class="td-del" @click.stop="deleteTodo(todo)">&times;</button>
              </div>
              <div v-if="!taskDetail.todos.length" class="td-empty">No todos yet</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Low Priority -->
      <div
        class="column"
        :class="{ 'drag-over': dragOverColumn === 'low' }"
        @dragover="onColumnDragOver('low', $event)"
        @dragleave="onColumnDragLeave('low')"
        @drop="onColumnDrop('low', $event)"
      >
        <div class="col-header">
          <span class="col-dot low"></span>
          <span class="col-title low">Low Priority</span>
          <span class="col-count">({{ lowTasks.length }})</span>
        </div>
        <div class="col-body">
          <div v-if="lowTasks.length === 0" class="col-empty">No low priority tasks</div>
          <div
            v-for="task in lowTasks"
            :key="task.id"
            class="task-card"
            :class="{ dragging: draggingId === task.id, 'claude-done': isSessionComplete(task), 'claude-waiting': isSessionWaiting(task) }"
            draggable="true"
            @dragstart="onDragStart(task, $event)"
            @dragend="onDragEnd"
            @click="toggleTask(task.id)"
            @dblclick.stop="smartOpen(task, $event)"
          >
            <div class="tc-top">
              <input
                v-if="editingNameId === task.id"
                class="tc-name-input"
                v-model="editingNameVal"
                @keyup.enter="saveEditName(task.id)"
                @keyup.escape="cancelEditName"
                @blur="saveEditName(task.id)"
                @click.stop
                autofocus
              />
              <span v-else class="tc-name" @click.stop="startEditName(task, $event)" title="Click to rename">{{ task.name }}</span>
              <div class="tc-top-btns" @click.stop>
                <button class="tc-icon-btn tc-open-btn" @click="smartOpen(task, $event)"
                  :title="getSession(task)?.is_running ? 'Focus terminal' : 'Open in editor'">
                  <svg v-if="getSession(task)?.is_running" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
                  <svg v-else width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
                </button>
                <button class="tc-icon-btn tc-hide-btn" @click="hideTask(task.id)" title="Hide task">
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"/><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"/><line x1="1" y1="1" x2="23" y2="23"/></svg>
                </button>
                <button class="tc-icon-btn tc-del-btn" @click="deleteTask(task.id)" title="Delete task">
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                </button>
              </div>
            </div>

            <!-- Claude session progress -->
            <div v-if="getSession(task)" class="tc-claude">
              <div class="tc-claude-dot" :class="getSession(task).output_status"></div>
              <span class="tc-claude-label">Claude</span>
              <template v-if="getSession(task).total_tasks > 0">
                <span class="tc-claude-steps">{{ getSession(task).completed_tasks }}/{{ getSession(task).total_tasks }} steps</span>
                <span class="tc-claude-bar">
                  <span class="tc-claude-fill" :style="{ width: (getSession(task).total_tasks ? getSession(task).completed_tasks / getSession(task).total_tasks * 100 : 0) + '%' }"></span>
                </span>
              </template>
              <span class="tc-claude-status" :class="getSession(task).output_status">
                {{ getSession(task).output_status === 'running' ? 'outputting...' : getSession(task).output_status === 'waiting' ? 'waiting for you...' : getSession(task).output_status === 'idle' ? 'idle' : 'stopped' }}
              </span>
            </div>

            <div class="tc-progress">
              <div class="tc-prog-labels">
                <span>Progress</span>
                <span class="tc-pct">{{ progressPct(task) }}%</span>
              </div>
              <div class="tc-prog-track">
                <div class="tc-prog-fill" :style="{ width: progressPct(task) + '%' }"></div>
              </div>
            </div>
            <div class="tc-status-row">
              <span class="tc-badge" :class="task.status">{{ statusLabel(task.status) }}</span>
              <div class="tc-actions" @click.stop>
                <button v-if="task.status==='active'" class="act-btn" @click="setStatus(task.id,'done')">Done</button>
                <button v-if="task.status==='active'" class="act-btn" @click="setStatus(task.id,'paused')">Pause</button>
                <button v-if="task.status==='paused'" class="act-btn" @click="setStatus(task.id,'active')">Resume</button>
                <button v-if="task.status==='done'" class="act-btn" @click="setStatus(task.id,'active')">Reopen</button>
              </div>
            </div>
            <div class="tc-footer">
              <span class="tc-dir" :title="task.directory">
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align:-1px;margin-right:2px"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>
                {{ dateStr(task.created_at) }}
              </span>
              <span class="tc-todo-count">
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align:-1px;margin-right:2px"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>
                {{ task.todo_done }}/{{ task.todo_total }} todos
              </span>
            </div>

            <!-- Expanded todos -->
            <div v-if="expandedId === task.id && taskDetail" class="tc-expand" @click.stop>
              <div class="td-header">
                <span>Todos</span>
                <span class="td-stat">{{ taskDetail.todos.filter(t=>t.done).length }} done</span>
                <span v-if="taskDetail.todos.filter(t=>t.done).length" class="td-clear" @click="clearDoneTodos">Clear</span>
              </div>
              <div class="td-input-row">
                <input v-model="newTodoText" placeholder="Add a todo..." @keyup.enter="addTodo" />
                <button class="td-add" @click="addTodo">+</button>
              </div>
              <div v-for="(todo, idx) in taskDetail.todos" :key="todo.id" class="td-item" :class="{done:todo.done}">
                <label class="td-check" @click.stop>
                  <input type="checkbox" :checked="todo.done" @change="toggleTodo(todo)" />
                  <span class="td-circle"></span>
                </label>
                <span class="td-text">{{ idx+1 }}. {{ todo.content }}</span>
                <button class="td-del" @click.stop="deleteTodo(todo)">&times;</button>
              </div>
              <div v-if="!taskDetail.todos.length" class="td-empty">No todos yet</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.page { max-width: 1200px; margin: 0 auto; padding: 24px 28px; }

/* ── Stats ── */
.stats-row { display: grid; grid-template-columns: repeat(4,1fr); gap: 16px; margin-bottom: 28px; }
.stat-card {
  background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius);
  padding: 20px 22px; display: flex; justify-content: space-between; align-items: center;
  box-shadow: var(--shadow);
}
.stat-info { display: flex; flex-direction: column; }
.stat-label { font-size: 13px; color: var(--text-secondary); margin-bottom: 4px; }
.stat-num { font-size: 32px; font-weight: 700; line-height: 1.1; }
.stat-num.green { color: var(--green); }
.stat-num.accent { color: var(--accent); }
.stat-num.orange { color: var(--orange); }
.stat-icon { width: 48px; height: 48px; border-radius: 12px; display: flex; align-items: center; justify-content: center; }
.si-blue { background: rgba(79,70,229,0.08); color: var(--accent); }
.si-green { background: rgba(34,197,94,0.08); color: var(--green); }
.si-accent { background: rgba(79,70,229,0.08); color: var(--accent); }
.si-orange { background: rgba(245,158,11,0.08); color: var(--orange); }

/* TV glitch — flicker once every 5s */
@keyframes tv-glitch {
  0%    { filter: blur(0); transform: translate(0,0) skewX(0); opacity: 1; }
  4%    { filter: blur(2px); transform: translate(-2px,1px) skewX(-3deg); opacity: 0.6; }
  5%    { filter: blur(0); transform: translate(3px,-1px) skewX(2deg); opacity: 1; }
  6%    { filter: blur(3px); transform: translate(-1px,2px) skewX(-2deg); opacity: 0.4; }
  7%    { filter: blur(0); transform: translate(2px,0) skewX(1deg); opacity: 0.9; }
  8%    { filter: blur(1.5px); transform: translate(-2px,-1px) skewX(-1deg); opacity: 0.5; }
  9%    { filter: blur(0); transform: translate(0,0) skewX(0); opacity: 1; }
  100%  { filter: blur(0); transform: translate(0,0) skewX(0); opacity: 1; }
}
.glitch.active {
  animation: tv-glitch 5s ease-in-out infinite;
}

/* ── Columns ── */
.columns { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; align-items: start; }
.column {
  background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius);
  box-shadow: var(--shadow); padding: 20px; min-height: 200px;
}
.col-header { display: flex; align-items: center; gap: 8px; margin-bottom: 16px; }
.col-dot { width: 10px; height: 10px; border-radius: 50%; }
.col-dot.high { background: var(--red); }
.col-dot.low { background: var(--accent); }
.col-title { font-size: 16px; font-weight: 600; }
.col-title.high { color: var(--red); }
.col-title.low { color: var(--accent); }
.col-count { font-size: 14px; color: var(--text-muted); }
.col-body { display: flex; flex-direction: column; gap: 12px; }
.col-empty { text-align: center; padding: 32px; color: var(--text-muted); font-size: 14px; }

/* Drag & drop */
.column.drag-over {
  border-color: var(--accent);
  background: var(--accent-light);
  box-shadow: 0 0 0 2px var(--accent), var(--shadow);
}
.task-card[draggable="true"] { cursor: grab; }
.task-card[draggable="true"]:active { cursor: grabbing; }
.task-card.dragging { opacity: 0.4; transform: scale(0.97); }

/* ── Task Card ── */
.task-card {
  background: var(--bg-primary); border: 1px solid var(--border); border-radius: var(--radius);
  padding: 16px 18px; cursor: pointer; transition: box-shadow 0.15s, border-color 0.15s;
}
.task-card:hover { border-color: var(--accent); box-shadow: var(--shadow-md); }

/* Claude task done — flashing border */
@keyframes done-border-flash {
  0%, 100% { border-color: var(--green); box-shadow: 0 0 8px rgba(34,197,94,0.3); }
  50% { border-color: var(--accent); box-shadow: 0 0 12px rgba(79,70,229,0.35); }
}
.task-card.claude-done {
  animation: done-border-flash 2s ease-in-out infinite;
}

/* Claude waiting for user decision — orange flash */
@keyframes waiting-border-flash {
  0%, 100% { border-color: var(--orange); box-shadow: 0 0 8px rgba(245,158,11,0.3); }
  50% { border-color: var(--red); box-shadow: 0 0 12px rgba(239,68,68,0.35); }
}
.task-card.claude-waiting {
  animation: waiting-border-flash 1.5s ease-in-out infinite;
}

.tc-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.tc-name {
  font-size: 15px; font-weight: 600; color: var(--text-primary);
  cursor: text; border-bottom: 1px dashed transparent; transition: border-color 0.15s;
}
.tc-name:hover { border-bottom-color: var(--accent); }
.tc-name-input {
  font-size: 15px; font-weight: 600; color: var(--text-primary);
  background: var(--bg-secondary); border: 1px solid var(--accent);
  border-radius: 4px; padding: 2px 6px; outline: none; width: auto; flex: 1;
  box-shadow: 0 0 0 3px rgba(79,70,229,0.08);
}
.tc-top-btns { display: flex; gap: 4px; }
.tc-icon-btn {
  width: 28px; height: 28px; border-radius: 6px; border: 1px solid var(--border);
  background: var(--bg-secondary); color: var(--text-muted);
  display: flex; align-items: center; justify-content: center; cursor: pointer;
  padding: 0; transition: all 0.15s;
}
.tc-icon-btn:hover { border-color: var(--accent); color: var(--accent); }
.tc-del-btn:hover { border-color: var(--red); color: var(--red); background: rgba(239,68,68,0.06); }
.tc-hide-btn:hover { border-color: var(--orange); color: var(--orange); background: rgba(245,158,11,0.06); }
.tc-open-btn:hover { border-color: var(--accent); color: var(--accent); background: rgba(79,70,229,0.06); }

/* Claude session progress */
.tc-claude {
  display: flex; align-items: center; gap: 8px;
  padding: 6px 10px; margin-bottom: 10px;
  background: rgba(79,70,229,0.04); border-radius: 6px;
  font-size: 12px;
}
.tc-claude-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--text-muted); flex-shrink: 0; transition: all 0.3s; }
.tc-claude-dot.running { background: var(--green); box-shadow: 0 0 6px var(--green); animation: pulse-dot 1.5s ease-in-out infinite; }
.tc-claude-dot.idle { background: var(--accent); box-shadow: 0 0 4px var(--accent); }
.tc-claude-dot.waiting { background: var(--orange); box-shadow: 0 0 6px var(--orange); animation: pulse-dot 1s ease-in-out infinite; }
.tc-claude-dot.stopped { background: var(--text-muted); }
@keyframes pulse-dot {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}
.tc-claude-label { font-weight: 600; color: var(--accent); }
.tc-claude-steps { color: var(--text-secondary); }
.tc-claude-bar { flex: 1; height: 4px; background: var(--border); border-radius: 2px; overflow: hidden; }
.tc-claude-fill { display: block; height: 100%; background: var(--accent); border-radius: 2px; transition: width 0.3s; }
.tc-claude-status { font-weight: 500; font-size: 11px; color: var(--text-muted); }
.tc-claude-status.running { color: var(--green); }
.tc-claude-status.idle { color: var(--accent); }
.tc-claude-status.waiting { color: var(--orange); }
.tc-claude-status.stopped { color: var(--text-muted); }

/* Progress */
.tc-progress { margin-bottom: 10px; }
.tc-prog-labels { display: flex; justify-content: space-between; font-size: 12px; color: var(--text-muted); margin-bottom: 5px; }
.tc-pct { font-weight: 600; color: var(--text-primary); }
.tc-prog-track { width: 100%; height: 6px; background: var(--border); border-radius: 3px; overflow: hidden; }
.tc-prog-fill { height: 100%; background: var(--accent); border-radius: 3px; transition: width 0.3s; }

/* Status + Actions */
.tc-status-row { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.tc-badge {
  display: inline-block; padding: 4px 12px; border-radius: 6px;
  font-size: 12px; font-weight: 600;
}
.tc-badge.active { background: rgba(34,197,94,0.12); color: #16a34a; }
.tc-badge.paused { background: rgba(245,158,11,0.12); color: #d97706; }
.tc-badge.done { background: rgba(79,70,229,0.1); color: var(--accent); }

.tc-actions { display: flex; gap: 4px; }
.act-btn {
  padding: 2px 8px; font-size: 11px; border: 1px solid var(--border);
  border-radius: 5px; background: var(--bg-secondary); color: var(--text-secondary);
  cursor: pointer; transition: all 0.15s;
}
.act-btn:hover { border-color: var(--accent); color: var(--accent); }

/* Footer */
.tc-footer { display: flex; justify-content: space-between; font-size: 12px; color: var(--text-muted); }
.tc-dir { max-width: 60%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* ── Expanded Todos ── */
.tc-expand { margin-top: 14px; border-top: 1px solid var(--border); padding-top: 12px; }

.td-header {
  display: flex; align-items: center; gap: 10px;
  font-size: 11px; text-transform: uppercase; color: var(--text-muted);
  letter-spacing: 0.5px; margin-bottom: 8px;
}
.td-stat { text-transform: none; font-size: 12px; color: var(--text-secondary); letter-spacing: 0; }
.td-clear {
  text-transform: none; font-size: 12px; color: var(--accent);
  cursor: pointer; letter-spacing: 0;
}
.td-clear:hover { text-decoration: underline; }

.td-input-row { display: flex; gap: 8px; margin-bottom: 6px; }
.td-input-row input {
  flex: 1; padding: 7px 10px; font-size: 13px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--bg-secondary); color: var(--text-primary);
  outline: none; width: auto;
}
.td-input-row input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px rgba(79,70,229,0.08); }
.td-add {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: var(--accent); color: #fff;
  font-size: 18px; font-weight: 600; cursor: pointer;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0; padding: 0;
}
.td-add:hover { background: var(--accent-hover); }

.td-item {
  display: flex; align-items: center; gap: 10px;
  padding: 9px 0; border-bottom: 1px solid var(--border);
  font-size: 14px; color: var(--text-primary);
}
.td-item:last-of-type { border-bottom: none; }
.td-item.done .td-text { text-decoration: line-through; color: var(--text-muted); }

.td-check {
  position: relative; display: flex; align-items: center; justify-content: center;
  flex-shrink: 0; cursor: pointer;
}
.td-check input { position: absolute; opacity: 0; width: 0; height: 0; pointer-events: none; }
.td-circle {
  display: block; width: 20px; height: 20px; border-radius: 50%;
  border: 2px solid var(--border); background: transparent; transition: all 0.15s;
}
.td-check input:checked + .td-circle { border-color: var(--accent); background: var(--accent); }
.td-check input:checked + .td-circle::after {
  content: ""; display: block; width: 6px; height: 10px;
  margin: 2px auto 0; border: solid #fff; border-width: 0 2px 2px 0; transform: rotate(45deg);
}
.td-check:hover .td-circle { border-color: var(--accent); }
.td-text { flex: 1; line-height: 1.4; }
.td-del {
  background: none; border: none; color: var(--text-muted);
  cursor: pointer; font-size: 18px; padding: 0 4px; line-height: 1;
  opacity: 0; transition: opacity 0.15s; flex-shrink: 0;
}
.td-item:hover .td-del { opacity: 1; }
.td-del:hover { color: var(--red); }
.td-empty { font-size: 13px; color: var(--text-muted); font-style: italic; padding: 8px 0; }
</style>
