<script setup lang="ts">
import type { EventListRead } from '~/types/api'

const { apiFetch } = useApi()

// Every event that hasn't ended yet, soonest first; filtering is client-side.
const { data: events, pending, error, refresh } = await useAsyncData(
  'home-directory',
  () => apiFetch<EventListRead[]>('/events', { params: { upcoming: true, limit: 100 } }),
  { server: false, default: () => [] as EventListRead[] },
)

type PriceFilter = 'all' | 'free' | 'paid'
type FormatFilter = 'all' | 'in_person' | 'online'

const query = ref('')
const price = ref<PriceFilter>('all')
const format = ref<FormatFilter>('all')

const priceOptions: { value: PriceFilter; label: string }[] = [
  { value: 'all', label: 'All prices' },
  { value: 'free', label: 'Free' },
  { value: 'paid', label: 'Paid' },
]
const formatOptions: { value: FormatFilter; label: string }[] = [
  { value: 'all', label: 'All formats' },
  { value: 'in_person', label: 'In person' },
  { value: 'online', label: 'Online' },
]

function matchesPrice(e: EventListRead): boolean {
  if (price.value === 'all') return true
  if (e.min_price === null) return false
  const n = parseFloat(e.min_price)
  return price.value === 'free' ? n === 0 : n > 0
}

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  return events.value.filter((e) => {
    if (!matchesPrice(e)) return false
    if (format.value === 'in_person' && e.is_online) return false
    if (format.value === 'online' && !e.is_online) return false
    if (!q) return true
    // Online events store a URL in `location`, so match on the word instead.
    const where = e.is_online ? 'online' : e.location ?? ''
    return [e.title, e.description ?? '', where].join(' ').toLowerCase().includes(q)
  })
})

const hasActiveFilters = computed(
  () => query.value.trim() !== '' || price.value !== 'all' || format.value !== 'all',
)

function resetFilters() {
  query.value = ''
  price.value = 'all'
  format.value = 'all'
}

const steps = [
  { title: 'Find an event', text: 'Browse concerts, festivals, conferences and more happening near you.', icon: 'bx-calendar' },
  { title: 'Pick your tickets', text: 'Choose from multiple ticket types and grab exactly the number you need.', icon: 'bx-purchase-tag' },
  { title: 'Secure checkout', text: 'Pay safely with card through our Stripe-powered checkout.', icon: 'bx-shield-quarter' },
  { title: 'Get your tickets', text: 'Your tickets appear instantly under My Tickets once payment succeeds.', icon: 'bx-check-circle' },
]

const pillClass = (active: boolean) =>
  active
    ? 'bg-brand-purple text-white'
    : 'text-[var(--ink-secondary)] hover:text-[var(--ink)]'
</script>

<template>
  <div>
    <!-- hero -->
    <section class="ren-hero-wash">
      <div class="max-w-6xl px-4 py-10 mx-auto sm:px-6 sm:py-14">
        <div class="max-w-3xl mx-auto text-center">
          <h1 class="text-3xl font-extrabold tracking-tight sm:text-5xl leading-[1.12]">
            Discover events and book tickets
            <span class="ren-gradient-text">you'll love</span>
          </h1>
          <p class="max-w-2xl mx-auto mt-4 text-base sm:text-lg" style="color: var(--ink-secondary)">
            From sold-out concerts to local meetups — find your next experience and
            book in seconds.
          </p>

          <!-- instant search -->
          <div class="max-w-xl mx-auto mt-7">
            <div
              class="flex items-center gap-2 p-1.5 border rounded-2xl shadow-brand"
              style="background-color: var(--bg-surface); border-color: var(--border-strong)"
            >
              <i class="ml-3 text-xl bx bx-search shrink-0" style="color: var(--ink-muted)" aria-hidden="true"></i>
              <input
                v-model="query"
                type="search"
                aria-label="Search events"
                placeholder="Search by name, description or location…"
                class="w-full py-2.5 text-sm bg-transparent sm:text-base focus:outline-none"
                style="color: var(--ink)"
              />
              <button
                v-if="query"
                type="button"
                aria-label="Clear search"
                class="flex items-center justify-center p-1.5 rounded-full hover:bg-[var(--bg-subtle)]"
                style="color: var(--ink-muted)"
                @click="query = ''"
              >
                <i class="text-lg bx bx-x" aria-hidden="true"></i>
              </button>
            </div>
          </div>
        </div>

        <!-- filter bar -->
        <div class="flex flex-wrap items-center justify-center gap-2 mt-6">
          <div
            role="group"
            aria-label="Filter by price"
            class="inline-flex rounded-full border p-0.5 text-xs"
            style="background-color: var(--bg-surface); border-color: var(--border-strong)"
          >
            <button
              v-for="opt in priceOptions"
              :key="opt.value"
              type="button"
              :aria-pressed="price === opt.value"
              class="px-3 py-1 font-medium transition-colors rounded-full"
              :class="pillClass(price === opt.value)"
              @click="price = opt.value"
            >{{ opt.label }}</button>
          </div>
          <div
            role="group"
            aria-label="Filter by format"
            class="inline-flex rounded-full border p-0.5 text-xs"
            style="background-color: var(--bg-surface); border-color: var(--border-strong)"
          >
            <button
              v-for="opt in formatOptions"
              :key="opt.value"
              type="button"
              :aria-pressed="format === opt.value"
              class="px-3 py-1 font-medium transition-colors rounded-full"
              :class="pillClass(format === opt.value)"
              @click="format = opt.value"
            >{{ opt.label }}</button>
          </div>
          <button
            v-if="hasActiveFilters"
            type="button"
            class="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold rounded-full text-brand-magenta hover:underline"
            @click="resetFilters"
          >
            <i class="bx bx-x" aria-hidden="true"></i> Reset filters
          </button>
        </div>
      </div>
    </section>

    <!-- directory -->
    <section aria-labelledby="directory-heading" class="max-w-6xl px-4 py-10 mx-auto sm:px-6">
      <div class="flex flex-wrap items-end justify-between gap-2">
        <h2 id="directory-heading" class="text-2xl font-bold tracking-tight">Upcoming events</h2>
        <p aria-live="polite" class="text-sm" style="color: var(--ink-muted)">
          <template v-if="!pending && !error">
            Showing {{ filtered.length }} {{ filtered.length === 1 ? 'event' : 'events' }}
          </template>
        </p>
      </div>

      <div v-if="pending" class="mt-8" style="color: var(--ink-muted)">Loading events…</div>
      <div
        v-else-if="error"
        role="alert"
        class="flex flex-wrap items-center gap-3 p-5 mt-8 rounded-2xl ren-subtle"
      >
        <span>We couldn't load events. Please try again.</span>
        <button
          type="button"
          class="px-4 py-2 text-sm font-semibold text-white rounded-full ren-gradient-bg"
          @click="refresh()"
        >Retry</button>
      </div>
      <div v-else-if="!events.length" class="p-8 mt-8 text-center rounded-2xl ren-subtle">
        No upcoming events yet. Check back soon!
      </div>
      <div v-else-if="!filtered.length" class="p-8 mt-8 text-center rounded-2xl ren-subtle">
        <p class="font-semibold">No events match those filters</p>
        <button
          type="button"
          class="px-4 py-2 mt-4 text-sm font-semibold border rounded-full hover:bg-[var(--bg-surface)]"
          style="border-color: var(--border-strong)"
          @click="resetFilters"
        >Reset filters</button>
      </div>
      <div v-else class="grid gap-5 mt-8 sm:grid-cols-2 lg:grid-cols-3">
        <EventCard v-for="event in filtered" :key="event.id" :event="event" />
      </div>
    </section>

    <!-- how it works -->
    <section class="max-w-6xl px-4 pb-14 mx-auto sm:px-6">
      <h2 class="text-2xl font-bold tracking-tight">How it works</h2>
      <div class="grid gap-5 mt-8 sm:grid-cols-2 lg:grid-cols-4">
        <div v-for="step in steps" :key="step.title" class="p-6 space-y-4 rounded-2xl ren-subtle">
          <div class="flex items-center justify-center w-12 h-12 text-white rounded-full ren-gradient-bg">
            <i class="text-2xl bx" :class="step.icon" aria-hidden="true"></i>
          </div>
          <div class="space-y-2">
            <h3 class="text-lg font-semibold">{{ step.title }}</h3>
            <p style="color: var(--ink-secondary)">{{ step.text }}</p>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
