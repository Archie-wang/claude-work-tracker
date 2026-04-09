import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { taskApi } from '../api.js'

export const useTaskStore = defineStore('tasks', () => {
  const tasks = ref([])
  const loading = ref(false)
  const filter = ref({ status: null, priority: null, type: null })

  const activeTasks = computed(() => tasks.value.filter(t => t.status === 'active'))
  const pausedTasks = computed(() => tasks.value.filter(t => t.status === 'paused'))
  const doneTasks = computed(() => tasks.value.filter(t => t.status === 'done'))

  const statusCounts = computed(() => ({
    active: activeTasks.value.length,
    paused: pausedTasks.value.length,
    done: doneTasks.value.length,
    total: tasks.value.length,
  }))

  async function fetchTasks() {
    loading.value = true
    try {
      const params = {}
      if (filter.value.status) params.status = filter.value.status
      if (filter.value.priority) params.priority = filter.value.priority
      if (filter.value.type) params.type = filter.value.type
      const { data } = await taskApi.list(params)
      tasks.value = data
    } finally {
      loading.value = false
    }
  }

  async function createTask(taskData) {
    const { data } = await taskApi.create(taskData)
    await fetchTasks()
    return data
  }

  async function updateTask(id, taskData) {
    const { data } = await taskApi.update(id, taskData)
    await fetchTasks()
    return data
  }

  async function deleteTask(id) {
    await taskApi.delete(id)
    await fetchTasks()
  }

  function setFilter(key, value) {
    filter.value[key] = value
    fetchTasks()
  }

  function clearFilter() {
    filter.value = { status: null, priority: null, type: null }
    fetchTasks()
  }

  return {
    tasks, loading, filter,
    activeTasks, pausedTasks, doneTasks, statusCounts,
    fetchTasks, createTask, updateTask, deleteTask,
    setFilter, clearFilter,
  }
})
