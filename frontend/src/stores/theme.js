import { ref } from 'vue'

const STORAGE_KEY = 'cc-tracker-theme'

const themes = [
  { id: 'light',  label: 'Light',  icon: '☀️' },
  { id: 'dark',   label: 'Dark',   icon: '🌙' },
  { id: 'ocean',  label: 'Ocean',  icon: '🌊' },
  { id: 'sunset', label: 'Sunset', icon: '🌅' },
  { id: 'aurora', label: 'Aurora', icon: '🌌' },
  { id: 'forest', label: 'Forest', icon: '🌲' },
]

const current = ref(localStorage.getItem(STORAGE_KEY) || 'light')

function applyTheme(id) {
  if (id === 'light') {
    document.documentElement.removeAttribute('data-theme')
  } else {
    document.documentElement.setAttribute('data-theme', id)
  }
}

function setTheme(id) {
  current.value = id
  localStorage.setItem(STORAGE_KEY, id)
  applyTheme(id)
}

function initTheme() {
  applyTheme(current.value)
}

export function useTheme() {
  return { themes, current, setTheme, initTheme }
}
