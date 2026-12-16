<script setup lang="ts">
import type { EventListRead } from '~/types/api'

// Port of the Floko Events homepage hero + directory. Ren events have no
// region/category/noise/room-size data yet (Features 36-38), so those filters
// treat them as null and only "All" matches.
const { apiFetch } = useApi()

const { data: events, pending, error, refresh } = await useAsyncData(
  'home-directory',
  () => apiFetch<EventListRead[]>('/events', { params: { upcoming: true, limit: 100 } }),
  { server: false, default: () => [] as EventListRead[] },
)

type PriceFilter = 'all' | 'free' | 'paid'
type FormatFilter = 'all' | 'in_person' | 'online'
type DateFilter = 'any' | 'week' | 'month'

const query = ref('')
const region = ref<string>('All Regions')
const category = ref<string>('All Categories')
const priceFilter = ref<PriceFilter>('all')
const formatFilter = ref<FormatFilter>('all')
const dateFilter = ref<DateFilter>('any')
const noiseFilter = ref<string>('all')
const sizeFilter = ref<string>('all')

const priceOptions = [
  ['all', 'All Prices'],
  ['free', 'Free'],
  ['paid', 'Paid'],
] as const
const formatOptions = [
  ['all', 'All Formats'],
  ['in_person', 'In-Person'],
  ['online', 'Online'],
] as const

const DAY_MS = 24 * 60 * 60 * 1000

const filteredEvents = computed(() => {
  const q = query.value.trim().toLowerCase()
  const now = Date.now()
  const weekAhead = now + 7 * DAY_MS
  const monthAhead = now + 30 * DAY_MS

  return events.value.filter((ev) => {
    // Ren events carry no region/category/noise/size yet: null for now.
    if (!matchesRegionFilter(null, region.value)) return false
    if (category.value !== 'All Categories') return false
    if (noiseFilter.value !== 'all') return false
    if (sizeFilter.value !== 'all') return false

    if (priceFilter.value !== 'all') {
      if (ev.min_price === null) return false
      const pounds = parseFloat(ev.min_price)
      if (priceFilter.value === 'free' && pounds !== 0) return false
      if (priceFilter.value === 'paid' && !(pounds > 0)) return false
    }
    if (formatFilter.value === 'in_person' && ev.is_online) return false
    if (formatFilter.value === 'online' && !ev.is_online) return false

    if (dateFilter.value !== 'any') {
      const ts = new Date(ev.start_datetime).getTime()
      if (!Number.isNaN(ts)) {
        if (dateFilter.value === 'week' && (ts < now - DAY_MS || ts > weekAhead)) return false
        if (dateFilter.value === 'month' && (ts < now - DAY_MS || ts > monthAhead)) return false
      }
    }

    if (q) {
      // Online events store a URL in `location`, so match on the word instead.
      const where = ev.is_online ? 'online' : ev.location ?? ''
      const haystack = [ev.title, ev.description ?? '', where].join(' ').toLowerCase()
      if (!haystack.includes(q)) return false
    }
    return true
  })
})

const hasActiveFilters = computed(
  () =>
    query.value.trim() !== '' ||
    region.value !== 'All Regions' ||
    category.value !== 'All Categories' ||
    priceFilter.value !== 'all' ||
    formatFilter.value !== 'all' ||
    dateFilter.value !== 'any' ||
    noiseFilter.value !== 'all' ||
    sizeFilter.value !== 'all',
)

function resetFilters() {
  query.value = ''
  region.value = 'All Regions'
  category.value = 'All Categories'
  priceFilter.value = 'all'
  formatFilter.value = 'all'
  dateFilter.value = 'any'
  noiseFilter.value = 'all'
  sizeFilter.value = 'all'
}

const countSuffix = computed(() => {
  if (region.value === 'All Regions') return ' across the UK'
  if (region.value === ONLINE_UK_WIDE_REGION) return ' online and UK-wide'
  return ` in ${region.value} (plus Online / UK-Wide)`
})

const CREATE_EVENT = '/dashboard/events/new'
</script>

<template>
  <div>
    <!-- Lavender Hero Section -->
    <section class="ren-hero-wash">
      <div class="max-w-6xl px-4 py-8 mx-auto sm:px-6 sm:py-12">
        <div class="grid gap-8 lg:grid-cols-12 lg:items-center">
          <!-- Left: Headline, Subhead & Instant Search -->
          <div class="text-center lg:col-span-7 lg:text-left">
            <div
              class="mb-4 inline-flex items-center gap-2 rounded-full border bg-white/80 dark:bg-white/10 px-3.5 py-1 text-xs font-semibold text-brand-purple-dark dark:text-[#d8b4fe]"
              style="border-color: var(--border-strong)"
            >
              <span class="w-2 h-2 rounded-full bg-brand-purple" />
              <span>Starting in Exeter &amp; Devon · Built for UK Business Networking</span>
            </div>

            <h1 class="text-3xl font-extrabold tracking-tight sm:text-5xl leading-[1.12]">
              Find UK business networking
              <span class="ren-gradient-text">without the hunt</span>
            </h1>

            <p
              class="mx-auto lg:mx-0 mt-3.5 max-w-2xl text-base sm:text-lg leading-relaxed"
              style="color: var(--ink-secondary)"
            >
              All your local business networking, finally in one place. From small roundtables to
              larger business events, find what suits you near you and book straight in.
            </p>

            <!-- Instant Search Bar -->
            <div class="max-w-xl mx-auto mt-6 lg:mx-0">
              <div
                class="flex items-center gap-2 rounded-2xl border p-1.5 shadow-brand"
                style="background-color: var(--bg-surface); border-color: var(--border-strong)"
              >
                <i class="ml-3 text-xl bx bx-search shrink-0" style="color: var(--ink-muted)" aria-hidden="true"></i>
                <input
                  v-model="query"
                  type="search"
                  placeholder="Search breakfast, women in business, property, AI..."
                  aria-label="Search networking events"
                  class="w-full bg-transparent py-2.5 text-sm sm:text-base focus:outline-none"
                  style="color: var(--ink)"
                />
                <button
                  v-if="query"
                  type="button"
                  aria-label="Clear search"
                  class="flex rounded-full p-1.5 hover:bg-[var(--bg-subtle)]"
                  style="color: var(--ink-muted)"
                  @click="query = ''"
                >
                  <i class="text-base bx bx-x" aria-hidden="true"></i>
                </button>
              </div>
            </div>
          </div>

          <!-- Right: Real-People Networking Photo Collage -->
          <div class="lg:col-span-5">
            <div class="grid grid-cols-2 gap-3">
              <div class="col-span-2 relative overflow-hidden rounded-2xl shadow-brand aspect-[16/10] bg-[var(--bg-subtle)]">
                <img
                  src="/images/community/exeter-packed-room.jpg"
                  alt="Real Exeter and Devon business owners networking together at a packed local room"
                  class="object-cover object-top w-full h-full"
                />
                <div class="absolute inset-0 pointer-events-none bg-gradient-to-t from-black/40 via-transparent to-transparent" />
                <div class="absolute bottom-3 left-3 inline-flex items-center gap-1.5 rounded-full bg-white/[0.92] dark:bg-[#1a1528]/90 px-3 py-1 text-[11px] font-semibold text-[#171226] dark:text-white shadow-sm backdrop-blur-sm">
                  <span class="w-2 h-2 rounded-full bg-emerald-500" />
                  <span>Real local business networking across the UK</span>
                </div>
              </div>
              <div class="overflow-hidden rounded-2xl shadow-sm aspect-[16/10] bg-[var(--bg-subtle)]">
                <img
                  src="/images/community/exeter-regus-group.jpg"
                  alt="Local Exeter business owners and hosts at a morning networking event"
                  class="object-cover object-top w-full h-full"
                />
              </div>
              <div class="overflow-hidden rounded-2xl shadow-sm aspect-[16/10] bg-[var(--bg-subtle)]">
                <img
                  src="/images/community/exeter-drakes-arms.jpg"
                  alt="Exeter business owners smiling outside The Drakes Arms after a local networking event"
                  class="object-cover object-top w-full h-full"
                />
              </div>
            </div>
          </div>
        </div>

        <!-- Quick Region Pills -->
        <div class="max-w-5xl mx-auto space-y-3 mt-7">
          <div class="flex flex-wrap items-center justify-center gap-2" role="group" aria-label="Filter by UK region">
            <button
              v-for="r in ['All Regions', ...REGIONS]"
              :key="r"
              type="button"
              :aria-pressed="region === r"
              class="rounded-full px-3.5 py-1.5 text-xs sm:text-sm font-medium transition-all"
              :class="region === r ? 'text-white shadow-sm ren-gradient-bg' : 'border hover:border-brand-purple'"
              :style="region === r ? undefined : 'background-color: var(--bg-surface); border-color: var(--border-strong); color: var(--ink-secondary)'"
              @click="region = r"
            >{{ r }}</button>
          </div>

          <!-- Category + Price/Format/Date Controls -->
          <div class="flex flex-wrap items-center justify-center gap-2 pt-1" role="group" aria-label="Filter by category">
            <button
              v-for="cat in ['All Categories', ...CATEGORIES]"
              :key="cat"
              type="button"
              :aria-pressed="category === cat"
              class="px-3 py-1 text-xs font-medium transition-colors rounded-full"
              :class="category === cat
                ? 'bg-brand-purple/15 text-brand-purple-dark dark:bg-[#a855f7]/25 dark:text-[#e9d5ff] ring-1 ring-brand-purple/40'
                : 'text-[var(--ink-muted)] hover:text-[var(--ink)] hover:bg-[var(--bg-surface)]'"
              @click="category = cat"
            >{{ cat }}</button>
          </div>

          <div class="flex flex-wrap items-center justify-center gap-2 pt-2">
            <div
              class="inline-flex rounded-full border p-0.5 text-xs"
              role="group"
              aria-label="Filter by price"
              style="background-color: var(--bg-surface); border-color: var(--border-strong)"
            >
              <button
                v-for="[val, label] in priceOptions"
                :key="val"
                type="button"
                :aria-pressed="priceFilter === val"
                class="px-3 py-1 font-medium transition-colors rounded-full"
                :class="priceFilter === val ? 'bg-brand-purple text-white' : 'text-[var(--ink-secondary)] hover:text-[var(--ink)]'"
                @click="priceFilter = val"
              >{{ label }}</button>
            </div>

            <div
              class="inline-flex rounded-full border p-0.5 text-xs"
              role="group"
              aria-label="Filter by format"
              style="background-color: var(--bg-surface); border-color: var(--border-strong)"
            >
              <button
                v-for="[val, label] in formatOptions"
                :key="val"
                type="button"
                :aria-pressed="formatFilter === val"
                class="px-3 py-1 font-medium transition-colors rounded-full"
                :class="formatFilter === val ? 'bg-brand-purple text-white' : 'text-[var(--ink-secondary)] hover:text-[var(--ink)]'"
                @click="formatFilter = val"
              >{{ label }}</button>
            </div>

            <select
              v-model="dateFilter"
              aria-label="Filter by date range"
              class="rounded-full px-3.5 py-1.5 text-xs font-medium ren-input"
            >
              <option value="any">Any date</option>
              <option value="week">This week</option>
              <option value="month">Next 30 days</option>
            </select>

            <select
              v-model="noiseFilter"
              aria-label="Filter by room noise level"
              class="rounded-full px-3.5 py-1.5 text-xs font-medium ren-input"
            >
              <option value="all">Any noise level</option>
              <option v-for="n in NOISE_LEVELS" :key="n" :value="n">{{ n }}</option>
            </select>

            <select
              v-model="sizeFilter"
              aria-label="Filter by room size"
              class="rounded-full px-3.5 py-1.5 text-xs font-medium ren-input"
            >
              <option value="all">Any room size</option>
              <option v-for="s in ROOM_SIZES" :key="s" :value="s">{{ s }}</option>
            </select>

            <button
              v-if="hasActiveFilters"
              type="button"
              class="inline-flex items-center gap-1 rounded-full px-3 py-1.5 text-xs font-semibold text-brand-magenta hover:underline"
              @click="resetFilters"
            >
              <i class="text-sm bx bx-x" aria-hidden="true"></i>
              Reset filters
            </button>
          </div>
        </div>
      </div>
    </section>

    <!-- Main Content Container -->
    <div class="max-w-6xl px-4 py-8 mx-auto space-y-10 sm:px-6">
      <!-- Friday Morning Digest Signup (visual only) -->
      <HomeDigestCard />

      <!-- Featured Events: Floko's three live featured listings, static until
           Ren has a featured flag (Feature 32). Hidden while filtering, like Floko. -->
      <section v-if="!hasActiveFilters" aria-labelledby="featured-heading" class="space-y-4">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 id="featured-heading" class="text-2xl font-bold tracking-tight">
              Featured Networking Events
            </h2>
          </div>
          <NuxtLink to="/advertise" class="text-xs font-semibold sm:text-sm text-brand-purple hover:underline">
            Feature your group →
          </NuxtLink>
        </div>

        <div class="grid gap-5 md:grid-cols-3">
          <EventCard v-for="l in FEATURED_LISTINGS" :key="l.url" :listing="l" highlighted />
        </div>
      </section>

      <!-- Full Filterable Event Directory -->
      <section aria-labelledby="directory-heading" class="space-y-5">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 id="directory-heading" class="text-2xl font-bold tracking-tight">
              {{ hasActiveFilters ? 'Matching Events' : 'All Upcoming UK Networking' }}
            </h2>
            <p class="text-sm mt-0.5" style="color: var(--ink-secondary)" aria-live="polite">
              <template v-if="!pending && !error">
                Showing {{ filteredEvents.length }} {{ filteredEvents.length === 1 ? 'event' : 'events' }}{{ countSuffix }}
              </template>
            </p>
          </div>
          <NuxtLink
            :to="CREATE_EVENT"
            class="inline-flex items-center gap-1.5 rounded-full border px-4 py-2 text-xs sm:text-sm font-semibold transition-colors hover:bg-[var(--bg-subtle)]"
            style="border-color: var(--border-strong)"
          >
            <span>Running a group? List free</span>
            <i class="text-base bx bx-right-arrow-alt text-brand-purple" aria-hidden="true"></i>
          </NuxtLink>
        </div>

        <div v-if="pending" class="p-10 text-center rounded-2xl ren-subtle" style="color: var(--ink-muted)">
          Loading events…
        </div>

        <div v-else-if="error" role="alert" class="p-10 space-y-3 text-center rounded-2xl ren-subtle">
          <p class="text-base font-semibold">We couldn't load events. Please try again.</p>
          <button
            type="button"
            class="px-4 py-2 text-sm font-semibold text-white rounded-full ren-gradient-bg"
            @click="refresh()"
          >Retry</button>
        </div>

        <div v-else-if="filteredEvents.length === 0" class="p-10 space-y-3 text-center rounded-2xl ren-subtle">
          <p class="text-base font-semibold">No events match those filters yet</p>
          <p class="max-w-md mx-auto text-sm" style="color: var(--ink-secondary)">
            Try widening your region or date filter, or list your own networking event in minutes.
          </p>
          <div class="flex flex-wrap justify-center gap-3 pt-2">
            <button
              type="button"
              class="px-4 py-2 text-sm font-semibold border rounded-full"
              style="border-color: var(--border-strong)"
              @click="resetFilters"
            >Show all events</button>
            <NuxtLink
              :to="CREATE_EVENT"
              class="px-4 py-2 text-sm font-semibold text-white rounded-full ren-gradient-bg"
            >List an Event Free</NuxtLink>
          </div>
        </div>

        <div v-else class="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          <EventCard v-for="ev in filteredEvents" :key="ev.id" :event="ev" />
        </div>
      </section>

      <!-- Visual Sponsor & Showcase Examples -->
      <SponsorExamples />

      <!-- Organiser Dual-Mode Value Strip -->
      <section class="p-6 rounded-3xl sm:p-8 ren-card-elevated">
        <div class="grid gap-6 md:grid-cols-3">
          <div class="space-y-1.5">
            <span class="inline-block rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-bold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
              £0 Forever
            </span>
            <h3 class="text-base font-bold">Free External Listings</h3>
            <p class="text-sm leading-relaxed" style="color: var(--ink-secondary)">
              Already using your own website or Eventbrite? List your event free and we send
              local UK attendees straight to your booking page.
            </p>
          </div>
          <div class="space-y-1.5">
            <span class="inline-block rounded-full px-2.5 py-0.5 text-xs font-bold bg-[var(--bg-tint)] text-brand-purple-dark dark:text-[#d8b4fe]">
              3.5% + 35p per paid ticket
            </span>
            <h3 class="text-base font-bold">Fair Direct Ticketing</h3>
            <p class="text-sm leading-relaxed" style="color: var(--ink-secondary)">
              Half the ticket fee of Eventbrite UK (6.95% + 59p). Free events stay £0, and guests
              book in 30 seconds without creating an account.
            </p>
          </div>
          <div class="space-y-1.5">
            <span class="inline-block rounded-full px-2.5 py-0.5 text-xs font-bold bg-pink-50 text-brand-magenta dark:bg-pink-950/50 dark:text-pink-300">
              Exeter &amp; Devon First
            </span>
            <h3 class="text-base font-bold">Regional B2B Discovery</h3>
            <p class="text-sm leading-relaxed" style="color: var(--ink-secondary)">
              Purpose-built for UK SME owners, with no nightclub gigs or yoga classes burying your
              networking event.
            </p>
          </div>
        </div>
      </section>

      <!-- Founder Story: Why Floko Exists -->
      <section
        aria-labelledby="why-ren-heading"
        class="relative p-6 overflow-hidden rounded-3xl sm:p-8 lg:p-10 ren-card-elevated"
      >
        <div class="max-w-3xl space-y-5">
          <div class="inline-flex items-center gap-2 rounded-full bg-[var(--bg-tint)] px-3 py-1 text-xs font-semibold uppercase tracking-wider text-brand-purple-dark dark:text-[#d8b4fe]">
            <span>Why Floko Exists</span>
          </div>

          <h2 id="why-ren-heading" class="text-2xl font-extrabold tracking-tight sm:text-3xl" style="color: var(--ink)">
            Built by a keen networker, for real local connections
          </h2>

          <p class="text-sm leading-relaxed sm:text-base" style="color: var(--ink-secondary)">
            So many business owners kept asking me which local networking events were actually
            worth going to. I have always loved networking, and Devon and the UK are full of
            brilliant breakfasts, lunches, and peer groups, but they are scattered across dozens
            of separate websites and LinkedIn posts. I built Floko Events so anyone can see what
            is on locally in one simple place, understand the vibe of the room before walking in,
            and book without the usual clutter.
          </p>

          <div
            class="flex flex-col gap-4 pt-5 border-t sm:flex-row sm:items-center sm:justify-between"
            style="border-color: var(--border)"
          >
            <div class="flex items-center gap-3">
              <div
                aria-hidden="true"
                class="flex h-11 w-11 shrink-0 items-center justify-center rounded-full border bg-[var(--bg-tint)] text-sm font-extrabold text-brand-purple-dark dark:text-[#d8b4fe]"
                style="border-color: var(--border-strong)"
              >
                ND
              </div>
              <div>
                <p class="text-sm font-bold" style="color: var(--ink)">Nicky Dunn</p>
                <p class="text-xs" style="color: var(--ink-muted)">Founder of Floko Events (Exeter, Devon)</p>
              </div>
            </div>

            <div class="flex flex-wrap items-center text-sm font-semibold gap-x-5 gap-y-2">
              <NuxtLink to="/about" class="inline-flex items-center gap-1.5 text-brand-purple-dark hover:underline dark:text-[#d8b4fe]">
                <span>Read more about Floko</span>
                <i class="text-base bx bx-right-arrow-alt" aria-hidden="true"></i>
              </NuxtLink>
              <NuxtLink
                :to="CREATE_EVENT"
                class="inline-flex items-center gap-1.5 transition-colors hover:text-brand-purple-dark"
                style="color: var(--ink-secondary)"
              >
                <span>List an event free</span>
                <i class="text-base bx bx-right-arrow-alt" aria-hidden="true"></i>
              </NuxtLink>
            </div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>
