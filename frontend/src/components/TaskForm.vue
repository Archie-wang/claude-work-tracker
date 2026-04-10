<script setup>
import { ref, onMounted } from 'vue'
import { claudeApi, taskApi } from '../api.js'

const props = defineProps({
  defaultPriority: { type: String, default: 'high' },
})
const emit = defineEmits(['close', 'created'])

const directory = ref('')
const priority = ref(props.defaultPriority)
const scanning = ref(false)
const saving = ref(false)
const detected = ref([])   // [{ directory, name, checked }]
const scanned = ref(false)

async function scan() {
  const dir = directory.value.trim()
  if (!dir) return
  scanning.value = true
  scanned.value = false
  try {
    const { data } = await claudeApi.scanDir(dir)
    detected.value = data.map(d => ({ ...d, checked: true }))
    scanned.value = true
  } catch (e) {
    detected.value = []
    scanned.value = true
  } finally {
    scanning.value = false
  }
}

function toggleAll(val) {
  detected.value.forEach(d => d.checked = val)
}

async function submit() {
  const items = detected.value.filter(d => d.checked)
  if (!items.length) return
  saving.value = true
  try {
    await taskApi.batchCreate({
      tasks: items.map(d => ({
        name: d.name,
        directory: d.directory,
        priority: priority.value,
      }))
    })
    // Save only the selected project directories (not the parent scan dir)
    const watchList = JSON.parse(localStorage.getItem('cc-tracker-watch') || '[]')
    for (const item of items) {
      if (!watchList.some(w => w.directory === item.directory)) {
        watchList.push({ directory: item.directory, name: item.name, priority: priority.value })
      }
    }
    localStorage.setItem('cc-tracker-watch', JSON.stringify(watchList))
    emit('created')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  priority.value = props.defaultPriority
})
</script>

<template>
  <div class="modal-overlay" @click.self="emit('close')">
    <div class="modal">
      <div class="modal-header">
        <h3>Scan & Add Tasks</h3>
        <button class="close-btn" @click="emit('close')">&times;</button>
      </div>
      <div class="modal-body">
        <label>
          Project Directory *
          <div class="scan-row">
            <input
              v-model="directory"
              placeholder="e.g. /Users/xxx/projects"
              autofocus
              @keyup.enter="scan"
            />
            <button class="scan-btn" @click="scan" :disabled="scanning || !directory.trim()">
              {{ scanning ? 'Scanning...' : 'Scan' }}
            </button>
          </div>
        </label>
        <label>
          Priority
          <div class="priority-row">
            <button
              class="priority-btn"
              :class="{ active: priority === 'high', high: priority === 'high' }"
              @click="priority = 'high'"
            >High</button>
            <button
              class="priority-btn"
              :class="{ active: priority === 'low', low: priority === 'low' }"
              @click="priority = 'low'"
            >Low</button>
          </div>
        </label>

        <!-- Scan results -->
        <div v-if="scanned" class="detect-section">
          <div class="detect-header">
            <span class="detect-label">Detected Claude Code Projects</span>
            <span class="detect-count">{{ detected.filter(d => d.checked).length }}/{{ detected.length }}</span>
            <span v-if="detected.length" class="detect-toggle" @click="toggleAll(!detected.every(d => d.checked))">
              {{ detected.every(d => d.checked) ? 'Deselect All' : 'Select All' }}
            </span>
          </div>
          <div v-if="detected.length === 0" class="detect-empty">
            No Claude Code projects found in this directory
          </div>
          <div v-for="item in detected" :key="item.directory" class="detect-item">
            <label class="detect-check">
              <input type="checkbox" v-model="item.checked" />
              <span class="detect-box"></span>
            </label>
            <div class="detect-info">
              <span class="detect-name">{{ item.name }}</span>
              <span class="detect-dir">{{ item.directory }}</span>
            </div>
          </div>
        </div>
      </div>
      <div class="modal-footer">
        <button @click="emit('close')">Cancel</button>
        <button
          class="primary"
          @click="submit"
          :disabled="saving || !detected.filter(d => d.checked).length"
        >
          {{ saving ? 'Creating...' : `Create ${detected.filter(d => d.checked).length} Tasks` }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.modal-overlay {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.25);
  display: flex; align-items: center; justify-content: center;
  z-index: 200;
}
.modal {
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: 16px;
  width: 520px;
  max-width: 90vw;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 20px 60px rgba(0,0,0,0.12);
}
.modal-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 18px 22px;
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}
.modal-header h3 { font-size: 16px; font-weight: 600; }
.close-btn {
  background: none; border: none;
  font-size: 22px; color: var(--text-muted);
  cursor: pointer; padding: 0; line-height: 1;
}
.close-btn:hover { color: var(--text-primary); }

.modal-body {
  padding: 22px;
  display: flex; flex-direction: column; gap: 16px;
  overflow-y: auto;
  flex: 1;
}
.modal-body > label {
  display: flex; flex-direction: column; gap: 6px;
  font-size: 13px; color: var(--text-secondary); font-weight: 500;
}

.scan-row {
  display: flex; gap: 8px;
}
.scan-row input { flex: 1; }
.scan-btn {
  padding: 8px 16px;
  background: var(--accent);
  color: #fff;
  border: none;
  border-radius: var(--radius-sm);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
}
.scan-btn:hover { background: var(--accent-hover); }
.scan-btn:disabled { opacity: 0.5; cursor: not-allowed; }

.priority-row { display: flex; gap: 8px; }
.priority-btn {
  flex: 1; padding: 8px;
  border: 2px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg-primary);
  color: var(--text-secondary);
  font-size: 13px; font-weight: 600;
  cursor: pointer; transition: all 0.15s;
}
.priority-btn:hover { border-color: var(--accent); }
.priority-btn.active.high {
  border-color: var(--red);
  background: rgba(239,68,68,0.06);
  color: var(--red);
}
.priority-btn.active.low {
  border-color: var(--accent);
  background: rgba(79,70,229,0.06);
  color: var(--accent);
}

/* Detected projects */
.detect-section { margin-top: 4px; }
.detect-header {
  display: flex; align-items: center; gap: 8px;
  margin-bottom: 10px;
}
.detect-label {
  font-size: 12px; font-weight: 600; color: var(--text-secondary);
  text-transform: uppercase; letter-spacing: 0.5px;
}
.detect-count {
  font-size: 12px; color: var(--text-muted);
  margin-left: auto;
}
.detect-toggle {
  font-size: 12px; color: var(--accent); cursor: pointer;
}
.detect-toggle:hover { text-decoration: underline; }

.detect-empty {
  padding: 20px; text-align: center;
  color: var(--text-muted); font-size: 13px;
}

.detect-item {
  display: flex; align-items: center; gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  margin-bottom: 6px;
  transition: border-color 0.15s;
}
.detect-item:hover { border-color: var(--accent); }

.detect-check {
  position: relative; display: flex; align-items: center;
  flex-shrink: 0; cursor: pointer;
}
.detect-check input {
  position: absolute; opacity: 0; width: 0; height: 0; pointer-events: none;
}
.detect-box {
  display: block; width: 18px; height: 18px;
  border: 2px solid var(--border); border-radius: 4px;
  background: transparent; transition: all 0.15s;
}
.detect-check input:checked + .detect-box {
  border-color: var(--accent); background: var(--accent);
}
.detect-check input:checked + .detect-box::after {
  content: ""; display: block; width: 5px; height: 9px;
  margin: 1px auto 0; border: solid #fff; border-width: 0 2px 2px 0;
  transform: rotate(45deg);
}

.detect-info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.detect-name { font-size: 14px; font-weight: 600; color: var(--text-primary); }
.detect-dir {
  font-size: 11px; color: var(--text-muted);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}

.modal-footer {
  display: flex; justify-content: flex-end; gap: 8px;
  padding: 16px 22px;
  border-top: 1px solid var(--border);
  flex-shrink: 0;
}
</style>
