<script setup lang="ts">
import type { EventRead } from '~/types/api'

// Port of the Floko Events card. Listing pages pass `min_price`
// (EventListRead); calendar and profile pages pass plain events, which show
// no price badge. Category, organiser, seats and room-vibe rows are omitted
// until Ren has that data (Features 35-37).
const props = defineProps<{ event: EventRead & { min_price?: string | null } }>()

const PHOTO_FALLBACK = '/images/events/hero-networking.jpg'

const photoSrc = computed(() => (props.event.image_url && props.event.image_url.trim()) || PHOTO_FALLBACK)
const href = computed(() => `/events/${props.event.id}`)
const where = computed(() =>
  props.event.is_online ? 'Online' : props.event.location || 'Location TBA',
)

const price = computed(() => {
  const raw = props.event.min_price
  if (typeof raw !== 'string') return null
  const pounds = parseFloat(raw)
  if (!Number.isFinite(pounds)) return null
  const pence = Math.round(pounds * 100)
  return pence === 0
    ? { free: true, text: 'Free' }
    : { free: false, text: formatGBP(pence, { compactWhole: true }) }
})
</script>

<template>
  <article
    class="flex flex-col justify-between overflow-hidden transition-all duration-200 group rounded-2xl hover:-translate-y-0.5 ren-card hover:shadow-brand"
  >
    <div>
      <!-- cover photo -->
      <NuxtLink
        :to="href"
        tabindex="-1"
        aria-hidden="true"
        class="relative block aspect-[2/1] w-full overflow-hidden bg-[var(--bg-subtle)]"
      >
        <img
          :src="photoSrc"
          :alt="event.title"
          loading="lazy"
          class="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.04]"
        />
        <div class="absolute inset-0 pointer-events-none bg-gradient-to-t from-black/35 via-transparent to-transparent" />
      </NuxtLink>

      <div class="p-5 pb-0">
        <!-- format badge -->
        <div class="mb-2.5 flex flex-wrap items-center gap-1.5">
          <span
            class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium"
            style="border-color: var(--border-strong); color: var(--ink-secondary)"
          >{{ formatFormatLabel(event.is_online ? 'online' : 'in_person') }}</span>
        </div>

        <!-- title & summary -->
        <NuxtLink :to="href" class="block focus:outline-none">
          <h3 class="text-lg font-bold leading-snug tracking-tight transition-colors group-hover:text-brand-purple">
            {{ event.title }}
          </h3>
        </NuxtLink>
        <p
          v-if="event.description"
          class="mt-1.5 text-sm leading-relaxed line-clamp-2"
          style="color: var(--ink-secondary)"
        >{{ event.description }}</p>

        <!-- key metadata -->
        <dl class="mt-4 space-y-1.5 text-xs sm:text-[13px]" style="color: var(--ink-secondary)">
          <div class="flex items-center gap-2">
            <dt class="sr-only">When</dt>
            <i class="bx bx-calendar shrink-0 text-[14px] text-brand-purple" aria-hidden="true"></i>
            <dd class="flex items-center gap-2">
              <span class="font-medium" style="color: var(--ink)">{{ formatEventDateShort(event.start_datetime) }}</span>
              <span class="inline-flex items-center gap-1" style="color: var(--ink-muted)">
                <i class="bx bx-time-five text-[12px]" aria-hidden="true"></i>
                {{ formatEventTimeRange(event.start_datetime, event.end_datetime) }}
              </span>
            </dd>
          </div>
          <div class="flex items-center gap-2">
            <dt class="sr-only">Where</dt>
            <i class="bx bx-map shrink-0 text-[14px] text-brand-magenta" aria-hidden="true"></i>
            <dd class="truncate">{{ where }}</dd>
          </div>
        </dl>
      </div>
    </div>

    <div class="flex items-center justify-between gap-3 px-5 pt-4 pb-5 mt-5 border-t" style="border-color: var(--border)">
      <div>
        <div class="flex flex-wrap items-baseline gap-1.5">
          <span
            v-if="price"
            class="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-bold"
            :class="price.free
              ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
              : 'bg-[var(--bg-tint)] text-brand-purple-dark dark:text-purple-300'"
          >{{ price.text }}</span>
          <span class="text-[11px]" style="color: var(--ink-muted)">Direct booking</span>
        </div>
      </div>
      <NuxtLink
        :to="href"
        class="inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-semibold text-white transition-all hover:opacity-95 ren-gradient-bg"
      >
        <i class="bx bx-purchase-tag text-[14px]" aria-hidden="true"></i>
        <span>Book Seat<span class="sr-only">: {{ event.title }}</span></span>
      </NuxtLink>
    </div>
  </article>
</template>
