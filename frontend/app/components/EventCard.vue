<script setup lang="ts">
import type { EventRead } from '~/types/api'

// Listing pages pass `min_price` (EventListRead); calendar and profile pages
// pass plain events, which simply show no price badge.
const props = defineProps<{ event: EventRead & { min_price?: string | null } }>()

const { formatDate, formatTime, formatPrice } = useFormat()

const EVENT_PLACEHOLDER =
  'https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=800&q=80'

const image = computed(() => props.event.image_url || EVENT_PLACEHOLDER)
const href = computed(() => `/events/${props.event.id}`)

// An online event's location is a URL, so say "Online" instead.
const where = computed(() =>
  props.event.is_online ? 'Online' : props.event.location || 'Location TBA',
)

const price = computed(() => {
  const raw = props.event.min_price
  if (typeof raw !== 'string') return null
  const n = parseFloat(raw)
  if (!Number.isFinite(n)) return null
  return n === 0
    ? { free: true, label: 'Free' }
    : { free: false, label: `From ${formatPrice(n)}` }
})
</script>

<template>
  <article
    class="flex flex-col justify-between overflow-hidden transition-all duration-200 group rounded-2xl ren-card hover:-translate-y-0.5 hover:shadow-brand"
  >
    <div>
      <NuxtLink
        :to="href"
        tabindex="-1"
        aria-hidden="true"
        class="relative block w-full overflow-hidden aspect-[2/1]"
        style="background-color: var(--bg-subtle)"
      >
        <img
          :src="image"
          :alt="event.title"
          loading="lazy"
          class="object-cover w-full h-full transition-transform duration-300 group-hover:scale-[1.04]"
        />
      </NuxtLink>

      <div class="p-5 pb-0">
        <div class="mb-2.5 flex flex-wrap items-center gap-1.5">
          <span
            class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium"
            style="border-color: var(--border-strong); color: var(--ink-secondary)"
          >{{ event.is_online ? 'Online' : 'In person' }}</span>
        </div>

        <NuxtLink :to="href" class="block rounded focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-purple">
          <h3 class="text-lg font-bold leading-snug tracking-tight transition-colors line-clamp-2 group-hover:text-brand-purple">
            {{ event.title }}
          </h3>
        </NuxtLink>
        <p
          v-if="event.description"
          class="mt-1.5 text-sm leading-relaxed line-clamp-2"
          style="color: var(--ink-secondary)"
        >{{ event.description }}</p>

        <dl class="mt-4 space-y-1.5 text-[13px]" style="color: var(--ink-secondary)">
          <div class="flex items-center gap-2">
            <dt class="sr-only">Date</dt>
            <i class="bx bx-calendar shrink-0 text-brand-purple" aria-hidden="true"></i>
            <dd class="flex flex-wrap items-center gap-x-2">
              <span class="font-medium" style="color: var(--ink)">{{ formatDate(event.start_datetime) }}</span>
              <span style="color: var(--ink-muted)">
                {{ formatTime(event.start_datetime) }}–{{ formatTime(event.end_datetime) }}
              </span>
            </dd>
          </div>
          <div class="flex items-center gap-2">
            <dt class="sr-only">Where</dt>
            <i class="bx bx-map shrink-0 text-brand-magenta" aria-hidden="true"></i>
            <dd class="truncate">{{ where }}</dd>
          </div>
        </dl>
      </div>
    </div>

    <div
      class="flex items-center justify-between gap-3 px-5 pt-4 pb-5 mt-5 border-t"
      style="border-color: var(--border)"
    >
      <span
        v-if="price"
        class="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-bold"
        :class="price.free
          ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
          : 'bg-[var(--bg-tint)] text-brand-purple-dark dark:text-purple-300'"
      >{{ price.label }}</span>
      <span v-else></span>
      <NuxtLink
        :to="href"
        class="inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-semibold text-white transition-opacity hover:opacity-95 ren-gradient-bg"
      >
        <i class="bx bx-purchase-tag" aria-hidden="true"></i>
        <span>Get tickets<span class="sr-only">: {{ event.title }}</span></span>
      </NuxtLink>
    </div>
  </article>
</template>
