<script setup lang="ts">
// Toggles the `dark` class on <html> and persists the choice. Both modes are
// stored explicitly so an OS dark preference can't override a light choice on
// reload; the pre-paint script in nuxt.config.ts reads the same key.
const isDark = ref(false)

onMounted(() => {
  isDark.value = document.documentElement.classList.contains('dark')
})

function toggle() {
  const next = !isDark.value
  document.documentElement.classList.toggle('dark', next)
  isDark.value = next
  try {
    localStorage.theme = next ? 'dark' : 'light'
  } catch {
    // Storage can be unavailable (private mode); the toggle still works.
  }
}
</script>

<template>
  <button
    type="button"
    :aria-label="isDark ? 'Switch to light mode' : 'Switch to dark mode'"
    class="inline-flex items-center justify-center border rounded-full w-9 h-9 transition-colors hover:bg-[var(--bg-subtle)]"
    style="border-color: var(--border-strong); color: var(--ink-secondary)"
    @click="toggle"
  >
    <i class="text-lg bx" :class="isDark ? 'bx-sun' : 'bx-moon'" aria-hidden="true"></i>
  </button>
</template>
