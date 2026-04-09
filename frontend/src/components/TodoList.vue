<script setup>
import { ref } from 'vue'
import { todoApi } from '../api.js'

const props = defineProps({
  taskId: String,
  todos: Array,
})
const emit = defineEmits(['updated'])
const newTodo = ref('')

async function addTodo() {
  if (!newTodo.value.trim()) return
  await todoApi.create(props.taskId, { content: newTodo.value.trim() })
  newTodo.value = ''
  emit('updated')
}

async function toggleTodo(todo) {
  await todoApi.update(todo.id, { done: !todo.done })
  emit('updated')
}

async function deleteTodo(todo) {
  await todoApi.delete(todo.id)
  emit('updated')
}

const editingId = ref(null)
const editContent = ref('')

function startEdit(todo) {
  editingId.value = todo.id
  editContent.value = todo.content
}

async function saveEdit(todo) {
  await todoApi.update(todo.id, { content: editContent.value })
  editingId.value = null
  emit('updated')
}

const sortedTodos = () => {
  if (!props.todos) return []
  return [...props.todos].sort((a, b) => a.order - b.order)
}
</script>

<template>
  <div class="todo-section">
    <div class="todo-header">
      <h4>
        TODO
        <span v-if="todos && todos.length > 0" class="todo-count">
          {{ todos.filter(t => t.done).length }}/{{ todos.length }}
        </span>
      </h4>
    </div>

    <div class="todo-list">
      <div
        v-for="todo in sortedTodos()"
        :key="todo.id"
        class="todo-item"
        :class="{ done: todo.done }"
      >
        <label class="todo-check">
          <input type="checkbox" :checked="todo.done" @change="toggleTodo(todo)" />
          <span v-if="editingId !== todo.id" class="todo-text">{{ todo.content }}</span>
          <input
            v-else
            v-model="editContent"
            class="todo-edit-input"
            @keyup.enter="saveEdit(todo)"
            @keyup.escape="editingId = null"
            autofocus
          />
        </label>
        <div class="todo-actions">
          <button v-if="editingId !== todo.id" class="small" @click="startEdit(todo)">Edit</button>
          <button v-if="editingId === todo.id" class="small primary" @click="saveEdit(todo)">Save</button>
          <button class="small danger" @click="deleteTodo(todo)">×</button>
        </div>
      </div>
    </div>

    <div class="todo-add">
      <input v-model="newTodo" placeholder="Add a TODO item..." @keyup.enter="addTodo" />
      <button class="small primary" @click="addTodo" :disabled="!newTodo.trim()">Add</button>
    </div>
  </div>
</template>

<style scoped>
.todo-section { margin-top: 20px; }
.todo-header { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.todo-header h4 { font-size: 14px; color: var(--text-secondary); display: flex; align-items: center; gap: 6px; }
.todo-count { font-size: 12px; color: var(--text-muted); }

.todo-list {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
}

.todo-item {
  display: flex; align-items: center; justify-content: space-between;
  padding: 8px 14px;
  border-bottom: 1px solid var(--border);
  transition: background 0.1s;
}
.todo-item:last-child { border-bottom: none; }
.todo-item:hover { background: var(--bg-hover); }
.todo-item.done .todo-text { text-decoration: line-through; color: var(--text-muted); }

.todo-check {
  display: flex; align-items: center; gap: 10px; flex: 1; cursor: pointer; font-size: 13px;
}
.todo-check input[type="checkbox"] { width: 16px; height: 16px; cursor: pointer; }
.todo-edit-input {
  flex: 1;
  background: var(--bg-primary);
  border: 1px solid var(--accent);
  border-radius: 4px;
  padding: 2px 8px;
  font-size: 13px;
  color: var(--text-primary);
}
.todo-actions { display: flex; gap: 4px; opacity: 0; transition: opacity 0.1s; }
.todo-item:hover .todo-actions { opacity: 1; }

.todo-add { display: flex; gap: 8px; margin-top: 8px; }
.todo-add input { flex: 1; }
</style>
