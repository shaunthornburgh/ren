<script setup lang="ts">
const { isAuthenticated, user, logout } = useAuth()
const router = useRouter()
const route = useRoute()

const open = ref(false) // mobile menu

const nav = computed(() => {
  const links = [
    { label: 'Home', to: '/' },
    { label: 'Events', to: '/events' },
    { label: 'My Tickets', to: '/my-tickets' },
  ]
  // Any signed-in user can host, so everyone gets the dashboard.
  if (isAuthenticated.value) {
    links.push({ label: 'Dashboard', to: '/dashboard' })
  }
  if (user.value?.role === 'admin') {
    links.push({ label: 'Admin', to: '/admin' })
  }
  return links
})

const CREATE_EVENT = '/dashboard/events/new'

// Home is active only on exactly `/`; other links on a path-prefix match.
function isActive(to: string) {
  if (to === '/') return route.path === '/'
  return route.path === to || route.path.startsWith(`${to}/`)
}

function linkClass(to: string) {
  return isActive(to)
    ? 'bg-[var(--bg-tint)] text-brand-purple-dark dark:text-purple-300'
    : 'text-[var(--ink-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--ink)]'
}

function signOut() {
  logout()
  open.value = false
  router.push('/')
}

// Close the mobile menu on navigation and on Escape.
watch(() => route.fullPath, () => {
  open.value = false
})

function onKeydown(e: KeyboardEvent) {
  if (open.value && e.key === 'Escape') open.value = false
}

onMounted(() => document.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))
</script>

<template>
  <header
    class="sticky top-0 z-40 border-b backdrop-blur-md"
    style="background-color: color-mix(in srgb, var(--bg-surface) 90%, transparent); border-color: var(--border)"
  >
    <div class="flex items-center justify-between h-16 max-w-6xl gap-3 px-4 mx-auto sm:px-6">
      <!-- wordmark -->
      <NuxtLink
        to="/"
        aria-label="Ren home"
        class="flex items-center gap-2.5 text-xl font-bold shrink-0 rounded-lg focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-purple"
      >
        <span class="flex items-center justify-center w-8 h-8 text-white rounded-lg ren-gradient-bg">
          <svg xmlns="http://www.w3.org/2000/svg" class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 5v2m0 4v2m0 4v2M5 5a2 2 0 00-2 2v3a2 2 0 110 4v3a2 2 0 002 2h14a2 2 0 002-2v-3a2 2 0 110-4V7a2 2 0 00-2-2H5z" /></svg>
        </span>
        <span>ren</span>
      </NuxtLink>

      <!-- desktop nav -->
      <nav class="items-center hidden gap-1 lg:flex" aria-label="Main navigation">
        <NuxtLink
          v-for="link in nav"
          :key="link.to"
          :to="link.to"
          :aria-current="isActive(link.to) ? 'page' : undefined"
          class="px-3 py-2 text-sm font-medium transition-colors rounded-full whitespace-nowrap"
          :class="linkClass(link.to)"
        >{{ link.label }}</NuxtLink>
      </nav>

      <div class="flex items-center gap-2">
        <ThemeToggle />

        <NotificationBell v-if="isAuthenticated" />

        <NuxtLink
          :to="CREATE_EVENT"
          class="hidden sm:inline-flex items-center gap-1.5 shrink-0 whitespace-nowrap rounded-full px-4 py-2 text-sm font-semibold text-white shadow-sm transition-transform hover:scale-[1.01] active:scale-[0.99] ren-gradient-bg"
        >
          <i class="text-base bx bx-plus-circle" aria-hidden="true"></i>
          <span>List an event</span>
        </NuxtLink>

        <AccountMenu v-if="isAuthenticated" />
        <NuxtLink
          v-else
          to="/login"
          class="hidden px-4 py-2 text-sm font-semibold border rounded-full lg:inline-flex transition-colors hover:bg-[var(--bg-subtle)]"
          style="border-color: var(--border-strong); color: var(--ink)"
        >Sign in</NuxtLink>

        <!-- mobile menu button -->
        <button
          type="button"
          class="inline-flex items-center justify-center border rounded-full lg:hidden w-9 h-9 transition-colors hover:bg-[var(--bg-subtle)]"
          style="border-color: var(--border-strong); color: var(--ink)"
          :aria-label="open ? 'Close menu' : 'Open menu'"
          :aria-expanded="open"
          aria-controls="mobile-menu"
          @click="open = !open"
        >
          <i class="text-xl bx" :class="open ? 'bx-x' : 'bx-menu'" aria-hidden="true"></i>
        </button>
      </div>
    </div>

    <!-- mobile menu panel -->
    <div
      v-show="open"
      id="mobile-menu"
      class="px-4 py-3 space-y-1 border-t lg:hidden"
      style="background-color: var(--bg-surface); border-color: var(--border)"
    >
      <nav aria-label="Mobile navigation" class="space-y-1">
        <NuxtLink
          v-for="link in nav"
          :key="link.to"
          :to="link.to"
          :aria-current="isActive(link.to) ? 'page' : undefined"
          class="block rounded-xl px-3.5 py-2.5 text-sm font-medium"
          :class="linkClass(link.to)"
        >{{ link.label }}</NuxtLink>
        <NuxtLink
          v-if="isAuthenticated"
          to="/account"
          class="block rounded-xl px-3.5 py-2.5 text-sm font-medium"
          :class="linkClass('/account')"
        >Settings</NuxtLink>
      </nav>
      <div class="pt-2 space-y-2">
        <NuxtLink
          :to="CREATE_EVENT"
          class="flex items-center justify-center w-full gap-2 px-4 py-2.5 text-sm font-semibold text-white rounded-full ren-gradient-bg"
        >
          <i class="text-base bx bx-plus-circle" aria-hidden="true"></i>
          <span>List an event</span>
        </NuxtLink>
        <button
          v-if="isAuthenticated"
          type="button"
          class="block w-full px-4 py-2.5 text-sm font-semibold border rounded-full transition-colors hover:bg-[var(--bg-subtle)]"
          style="border-color: var(--border-strong); color: var(--ink)"
          @click="signOut"
        >Sign out</button>
        <NuxtLink
          v-else
          to="/login"
          class="block w-full px-4 py-2.5 text-sm font-semibold text-center border rounded-full transition-colors hover:bg-[var(--bg-subtle)]"
          style="border-color: var(--border-strong); color: var(--ink)"
        >Sign in</NuxtLink>
      </div>
    </div>
  </header>
</template>
