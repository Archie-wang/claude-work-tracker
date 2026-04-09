<script setup>
import { ref, watch } from 'vue'
import { claudeApi } from '../api.js'

const props = defineProps({
  sessions: { type: Array, required: true },
  group: { type: String, default: 'running' },
})

const expandedId = ref(null)
const sessionTodos = ref({})
const newTodoText = ref({})
const editorTypes = ref({})  // { project_dir: 'vscode' | 'cursor' }

function toggle(id) {
  if (expandedId.value === id) {
    expandedId.value = null
  } else {
    expandedId.value = id
    fetchTodos(id)
  }
}

async function fetchTodos(sessionId) {
  try {
    const { data } = await claudeApi.listTodos(sessionId)
    sessionTodos.value = { ...sessionTodos.value, [sessionId]: data }
  } catch (e) {
    console.error('Failed to fetch todos:', e)
  }
}

async function fetchEditorType(projectDir) {
  if (!projectDir || editorTypes.value[projectDir]) return
  try {
    const { data } = await claudeApi.detectEditor(projectDir)
    editorTypes.value = { ...editorTypes.value, [projectDir]: data.editor }
  } catch (e) {
    editorTypes.value = { ...editorTypes.value, [projectDir]: 'vscode' }
  }
}

function getEditorType(projectDir) {
  return editorTypes.value[projectDir] || 'vscode'
}

function editorLabel(projectDir) {
  return getEditorType(projectDir) === 'cursor' ? 'Cursor' : 'VS Code'
}

function projectName(dir) {
  if (!dir) return 'Unknown Project'
  const parts = dir.split('/')
  return parts[parts.length - 1] || parts[parts.length - 2] || dir
}

function progressPercent(s) {
  if (!s.total_tasks) return 0
  return Math.round(s.completed_tasks / s.total_tasks * 100)
}

function statusLabel(s) {
  if (s.is_running && s.in_progress_tasks > 0) return 'Running'
  if (s.is_running) return 'Running'
  if (s.total_tasks > 0 && s.completed_tasks === s.total_tasks) return 'Done'
  return 'Stopped'
}

function statusClass(s) {
  const label = statusLabel(s)
  if (label === 'Running') return 'running'
  if (label === 'Done') return 'done'
  return 'stopped'
}

async function openEditor(projectDir, event) {
  event.stopPropagation()
  try {
    await claudeApi.openEditor(projectDir)
  } catch (e) {
    alert('Failed to open editor: ' + (e.response?.data?.detail || e.message))
  }
}

async function focusTerminal(sessionId, event) {
  event.stopPropagation()
  try {
    await claudeApi.focusTerminal(sessionId)
  } catch (e) {
    alert('Failed to focus terminal: ' + (e.response?.data?.detail || e.message))
  }
}

async function addTodo(sessionId) {
  const text = (newTodoText.value[sessionId] || '').trim()
  if (!text) return
  await claudeApi.createTodo(sessionId, text)
  newTodoText.value = { ...newTodoText.value, [sessionId]: '' }
  await fetchTodos(sessionId)
}

async function toggleTodo(todo) {
  await claudeApi.updateTodo(todo.id, { done: !todo.done })
  await fetchTodos(todo.session_id)
}

async function deleteTodo(todo) {
  await claudeApi.deleteTodo(todo.id)
  await fetchTodos(todo.session_id)
}

function getTodos(sessionId) {
  return sessionTodos.value[sessionId] || []
}

function doneCount(sessionId) {
  return getTodos(sessionId).filter(t => t.done).length
}

function todoCount(sessionId) {
  return getTodos(sessionId).filter(t => !t.done).length
}

async function clearDone(sessionId) {
  const todos = getTodos(sessionId).filter(t => t.done)
  for (const t of todos) {
    await claudeApi.deleteTodo(t.id)
  }
  await fetchTodos(sessionId)
}

// Preload todos and editor types for all sessions
watch(() => props.sessions, (list) => {
  for (const s of list) {
    if (!sessionTodos.value[s.session_id]) {
      fetchTodos(s.session_id)
    }
    if (s.project_dir) {
      fetchEditorType(s.project_dir)
    }
  }
}, { immediate: true })
</script>

<template>
  <div
    v-for="s in sessions"
    :key="s.session_id"
    class="session-card"
    @click="toggle(s.session_id)"
  >
    <!-- Card Header -->
    <div class="card-top">
      <div class="card-name">{{ projectName(s.project_dir) }}</div>
      <div class="card-actions">
        <button
          v-if="s.is_running"
          class="action-btn terminal-btn"
          @click="focusTerminal(s.session_id, $event)"
          title="Focus terminal"
        >
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align:-2px"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
          Terminal
        </button>
        <button class="action-btn editor-btn" @click="openEditor(s.project_dir, $event)" :title="`Open in ${editorLabel(s.project_dir)}`">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align:-2px"><rect x="2" y="3" width="20" height="14" rx="2" ry="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
          {{ editorLabel(s.project_dir) }}
        </button>
      </div>
    </div>

    <!-- Progress -->
    <div class="card-progress-section">
      <div class="card-progress-labels">
        <span class="card-progress-label">Progress</span>
        <span class="card-progress-pct">{{ progressPercent(s) }}%</span>
      </div>
      <div class="card-progress-track">
        <div class="card-progress-fill" :style="{ width: progressPercent(s) + '%' }"></div>
      </div>
    </div>

    <!-- Status badge -->
    <div class="card-status-row">
      <span class="status-badge" :class="statusClass(s)">{{ statusLabel(s) }}</span>
    </div>

    <!-- Footer -->
    <div class="card-footer">
      <span class="card-dir" :title="s.project_dir">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align:-1px;margin-right:3px"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>
        {{ s.project_dir }}
      </span>
      <span class="card-todo-count">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="vertical-align:-1px;margin-right:2px"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>
        {{ s.completed_tasks }}/{{ s.total_tasks }} steps
      </span>
    </div>

    <!-- Expanded: Claude tasks + My Todos -->
    <div v-if="expandedId === s.session_id" class="card-expand" @click.stop>
      <!-- Claude auto-detected tasks -->
      <div class="expand-section" v-if="s.tasks.length">
        <div class="expand-label">Claude Steps</div>
        <div v-for="task in s.tasks" :key="task.id" class="step-item" :class="task.status">
          <span class="step-icon">
            <template v-if="task.status === 'completed'">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="var(--accent)" stroke="white" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="9 12 11 14 15 10"/></svg>
            </template>
            <template v-else-if="task.status === 'in_progress'">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--green)" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
            </template>
            <template v-else>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--text-muted)" stroke-width="2"><circle cx="12" cy="12" r="10"/></svg>
            </template>
          </span>
          <span class="step-text">{{ task.subject }}</span>
          <span class="badge" :class="task.status">{{ task.status }}</span>
        </div>
      </div>

      <!-- My Todos -->
      <div class="expand-section todos-section">
        <div class="expand-label">
          <span>My Todos</span>
          <span class="todos-stat">{{ doneCount(s.session_id) }} done</span>
          <span v-if="doneCount(s.session_id) > 0" class="todos-clear" @click="clearDone(s.session_id)">Clear</span>
        </div>
        <div class="todo-input-row">
          <input
            v-model="newTodoText[s.session_id]"
            placeholder="Add a todo..."
            @keyup.enter="addTodo(s.session_id)"
          />
          <button class="todo-add-btn" @click="addTodo(s.session_id)">+</button>
        </div>
        <div
          v-for="(todo, idx) in getTodos(s.session_id)"
          :key="todo.id"
          class="todo-row"
          :class="{ done: todo.done }"
        >
          <label class="todo-check" @click.stop>
            <input type="checkbox" :checked="todo.done" @change="toggleTodo(todo)" />
            <span class="todo-circle"></span>
          </label>
          <span class="todo-text">{{ idx + 1 }}. {{ todo.content }}</span>
          <button class="todo-del" @click.stop="deleteTodo(todo)">&times;</button>
        </div>
        <div v-if="!getTodos(s.session_id).length" class="todo-empty">No todos yet</div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* ── Session Card ── */
.session-card {
  background: var(--bg-primary);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 18px 20px;
  cursor: pointer;
  transition: box-shadow 0.15s, border-color 0.15s;
}
.session-card:hover {
  border-color: var(--accent);
  box-shadow: var(--shadow-md);
}

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
}
.card-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.vscode-btn {
  padding: 4px 10px;
  font-size: 11px;
  font-weight: 600;
  border: 1px solid var(--accent);
  border-radius: 6px;
  background: transparent;
  color: var(--accent);
  cursor: pointer;
  transition: all 0.15s;
  white-space: nowrap;
}
.vscode-btn:hover { background: var(--accent); color: #fff; }

.card-actions {
  display: flex;
  gap: 6px;
  align-items: center;
}

.action-btn {
  padding: 4px 10px;
  font-size: 11px;
  font-weight: 600;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s;
  white-space: nowrap;
}

.editor-btn {
  border: 1px solid var(--accent);
  background: transparent;
  color: var(--accent);
}
.editor-btn:hover { background: var(--accent); color: #fff; }

.terminal-btn {
  border: 1px solid var(--green, #16a34a);
  background: transparent;
  color: var(--green, #16a34a);
}
.terminal-btn:hover { background: var(--green, #16a34a); color: #fff; }

/* Progress */
.card-progress-section { margin-bottom: 12px; }
.card-progress-labels {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}
.card-progress-label { font-size: 12px; color: var(--text-muted); }
.card-progress-pct { font-size: 13px; font-weight: 600; color: var(--text-primary); }

.card-progress-track {
  width: 100%;
  height: 6px;
  background: var(--border);
  border-radius: 3px;
  overflow: hidden;
}
.card-progress-fill {
  height: 100%;
  background: var(--accent);
  border-radius: 3px;
  transition: width 0.3s;
  min-width: 0;
}

/* Status */
.card-status-row { margin-bottom: 14px; }
.status-badge {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
}
.status-badge.running { background: rgba(34,197,94,0.12); color: #16a34a; }
.status-badge.done { background: rgba(79,70,229,0.1); color: var(--accent); }
.status-badge.stopped { background: rgba(107,114,128,0.1); color: var(--text-secondary); }

/* Footer */
.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  color: var(--text-muted);
}
.card-dir {
  max-width: 60%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.card-todo-count {
  white-space: nowrap;
}

/* ── Expanded Panel ── */
.card-expand {
  margin-top: 16px;
  border-top: 1px solid var(--border);
  padding-top: 14px;
}

.expand-section {
  margin-bottom: 14px;
}
.expand-section:last-child { margin-bottom: 0; }

.expand-label {
  font-size: 11px;
  text-transform: uppercase;
  color: var(--text-muted);
  letter-spacing: 0.5px;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 10px;
}

/* Steps */
.step-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 0;
  font-size: 13px;
}
.step-icon { flex-shrink: 0; display: flex; align-items: center; }
.step-text { flex: 1; }
.step-item.completed .step-text {
  text-decoration: line-through;
  color: var(--text-muted);
}
.step-item.in_progress .step-text { color: var(--green); }

/* ── My Todos ── */
.todos-section { border-top: 1px solid var(--border); padding-top: 14px; }

.todos-stat {
  font-size: 12px;
  text-transform: none;
  letter-spacing: 0;
  color: var(--text-secondary);
  font-weight: 400;
}
.todos-clear {
  font-size: 12px;
  text-transform: none;
  letter-spacing: 0;
  color: var(--accent);
  cursor: pointer;
  font-weight: 400;
}
.todos-clear:hover { text-decoration: underline; }

.todo-input-row {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}
.todo-input-row input {
  flex: 1;
  padding: 7px 10px;
  font-size: 13px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg-secondary);
  color: var(--text-primary);
  outline: none;
  width: auto;
}
.todo-input-row input:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(79,70,229,0.08);
}
.todo-add-btn {
  width: 32px; height: 32px;
  border: 1px solid var(--accent);
  border-radius: var(--radius-sm);
  background: var(--accent);
  color: #fff;
  font-size: 18px; font-weight: 600;
  cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
  padding: 0;
}
.todo-add-btn:hover { background: var(--accent-hover); }

.todo-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 0;
  border-bottom: 1px solid var(--border);
  font-size: 14px;
  color: var(--text-primary);
}
.todo-row:last-of-type { border-bottom: none; }
.todo-row.done .todo-text {
  text-decoration: line-through;
  color: var(--text-muted);
}

/* Circular checkbox */
.todo-check {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  cursor: pointer;
}
.todo-check input {
  position: absolute;
  opacity: 0;
  width: 0; height: 0;
  pointer-events: none;
}
.todo-circle {
  display: block;
  width: 20px; height: 20px;
  border-radius: 50%;
  border: 2px solid var(--border);
  background: transparent;
  transition: all 0.15s;
}
.todo-check input:checked + .todo-circle {
  border-color: var(--accent);
  background: var(--accent);
}
.todo-check input:checked + .todo-circle::after {
  content: "";
  display: block;
  width: 6px; height: 10px;
  margin: 2px auto 0;
  border: solid #fff;
  border-width: 0 2px 2px 0;
  transform: rotate(45deg);
}
.todo-check:hover .todo-circle { border-color: var(--accent); }

.todo-text { flex: 1; line-height: 1.4; }

.todo-del {
  background: none; border: none;
  color: var(--text-muted);
  cursor: pointer;
  font-size: 18px;
  padding: 0 4px;
  line-height: 1;
  opacity: 0;
  transition: opacity 0.15s;
  flex-shrink: 0;
}
.todo-row:hover .todo-del { opacity: 1; }
.todo-del:hover { color: var(--red); }

.todo-empty {
  font-size: 13px;
  color: var(--text-muted);
  font-style: italic;
  padding: 8px 0;
}
</style>
