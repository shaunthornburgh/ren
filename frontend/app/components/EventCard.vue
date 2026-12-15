<script setup lang="ts">
import type { EventRead } from '~/types/api'
import type { FeaturedListing } from '~/utils/directory'

// Port of the Floko Events card. Pass either a Ren `event` (listing pages add
// `min_price`; calendar and profile pages don't, so they show no price badge)
// or a static Floko `listing` (homepage Featured block). Ren events have no
// category, organiser or room-vibe data yet (Features 36-38), so they show
// neutral placeholders, and they're always booked directly on Ren.
const props = defineProps<{
  event?: EventRead & { min_price?: string | null }
  listing?: FeaturedListing
  highlighted?: boolean
}>()

const PHOTO_FALLBACK = '/images/events/hero-networking.jpg'

interface CardView {
  title: string
  summary: string | null
  image: string
  href: string
  external: boolean
  featured: boolean
  category: string
  format: string
  start: string
  end: string
  where: string
  organiser: string
  vibe: string
  price: { free: boolean; text: string } | null
}

function priceFromPence(pence: number) {
  return pence === 0
    ? { free: true, text: 'Free' }
    : { free: false, text: formatGBP(pence, { compactWhole: true }) }
}

const v = computed<CardView>(() => {
  const l = props.listing
  if (l) {
    return {
      title: l.title,
      summary: l.summary,
      image: l.image,
      href: l.url,
      external: true,
      featured: true,
      category: l.category,
      format: l.format,
      start: l.startIso,
      end: l.endIso,
      where: l.where,
      organiser: l.organiser,
      vibe: l.vibe,
      price: priceFromPence(l.pricePence),
    }
  }
  const e = props.event!
  const raw = e.min_price
  const pounds = typeof raw === 'string' ? parseFloat(raw) : NaN
  return {
    title: e.title,
    summary: e.description,
    image: (e.image_url && e.image_url.trim()) || PHOTO_FALLBACK,
    href: `/events/${e.id}`,
    external: false,
    featured: false,
    category: 'Networking',
    format: e.is_online ? 'online' : 'in_person',
    start: e.start_datetime,
    end: e.end_datetime,
    where: e.is_online ? 'Online' : e.location || 'Location TBA',
    organiser: 'Event organiser',
    vibe: 'Room vibe coming soon',
    price: Number.isFinite(pounds) ? priceFromPence(Math.round(pounds * 100)) : null,
  }
})

// External listings open the organiser's site in a new tab.
const linkAttrs = computed(() =>
  v.value.external
    ? { to: v.value.href, external: true, target: '_blank', rel: 'noopener noreferrer' }
    : { to: v.value.href },
)
</script>

<template>
  <article
    class="flex flex-col justify-between overflow-hidden transition-all duration-200 group rounded-2xl hover:-translate-y-0.5"
    :class="highlighted ? 'ren-card-elevated ring-1 ring-[#8b2cf5]/25' : 'ren-card hover:shadow-brand'"
  >
    <div>
      <!-- cover photo -->
      <NuxtLink
        v-bind="linkAttrs"
        tabindex="-1"
        aria-hidden="true"
        class="relative block aspect-[2/1] w-full overflow-hidden bg-[var(--bg-subtle)]"
      >
        <img
          :src="v.image"
          :alt="v.title"
          loading="lazy"
          class="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.04]"
        />
        <div class="absolute inset-0 pointer-events-none bg-gradient-to-t from-black/35 via-transparent to-transparent" />
        <div class="absolute left-3 top-3 flex flex-wrap items-center gap-1.5">
          <span
            v-if="v.featured"
            class="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold text-white ren-gradient-bg shadow-sm"
          >
            <i class="bx bxs-magic-wand text-[12px]" aria-hidden="true"></i>
            Featured
          </span>
        </div>
      </NuxtLink>

      <div class="p-5 pb-0">
        <!-- category & format badges -->
        <div class="mb-2.5 flex flex-wrap items-center gap-1.5">
          <span
            class="inline-flex items-center rounded-full px-2.5 py-0.5 text-[11px] font-medium bg-[var(--bg-tint)] text-brand-purple-dark dark:text-[#d8b4fe]"
          >{{ v.category }}</span>
          <span
            class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium"
            style="border-color: var(--border-strong); color: var(--ink-secondary)"
          >{{ formatFormatLabel(v.format) }}</span>
        </div>

        <!-- title & summary -->
        <NuxtLink v-bind="linkAttrs" class="block focus:outline-none">
          <h3 class="text-lg font-bold leading-snug tracking-tight transition-colors group-hover:text-brand-purple">
            {{ v.title }}
          </h3>
        </NuxtLink>
        <p
          v-if="v.summary"
          class="mt-1.5 text-sm leading-relaxed line-clamp-2"
          style="color: var(--ink-secondary)"
        >{{ v.summary }}</p>

        <!-- key metadata -->
        <dl class="mt-4 space-y-1.5 text-xs sm:text-[13px]" style="color: var(--ink-secondary)">
          <div class="flex items-center gap-2">
            <dt class="sr-only">When</dt>
            <i class="bx bx-calendar shrink-0 text-[14px] text-brand-purple" aria-hidden="true"></i>
            <dd class="flex items-center gap-2">
              <span class="font-medium" style="color: var(--ink)">{{ formatEventDateShort(v.start) }}</span>
              <span class="inline-flex items-center gap-1" style="color: var(--ink-muted)">
                <i class="bx bx-time-five text-[12px]" aria-hidden="true"></i>
                {{ formatEventTimeRange(v.start, v.end) }}
              </span>
            </dd>
          </div>
          <div class="flex items-center gap-2">
            <dt class="sr-only">Where</dt>
            <i class="bx bx-map shrink-0 text-[14px] text-brand-magenta" aria-hidden="true"></i>
            <dd class="truncate">{{ v.where }}</dd>
          </div>
          <div class="flex items-center gap-2">
            <dt class="sr-only">Organiser</dt>
            <i class="bx bx-group shrink-0 text-[14px]" style="color: var(--ink-muted)" aria-hidden="true"></i>
            <dd class="truncate">{{ v.organiser }}</dd>
          </div>
        </dl>

        <!-- compact room vibe strip -->
        <div
          class="mt-3.5 flex flex-wrap items-center gap-x-2 gap-y-1 border-t pt-3 text-[11px]"
          style="border-color: var(--border); color: var(--ink-muted)"
        >
          <i class="bx bx-volume-full shrink-0 text-[12px] text-brand-purple" aria-hidden="true"></i>
          <span class="sr-only">Room vibe:</span>
          <span class="truncate">{{ v.vibe }}</span>
        </div>
      </div>
    </div>

    <div class="flex items-center justify-between gap-3 px-5 pt-4 pb-5 mt-5 border-t" style="border-color: var(--border)">
      <div>
        <div class="flex flex-wrap items-baseline gap-1.5">
          <span
            v-if="v.price"
            class="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-bold"
            :class="v.price.free
              ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
              : 'bg-[var(--bg-tint)] text-brand-purple-dark dark:text-purple-300'"
          >{{ v.price.text }}</span>
          <span class="text-[11px]" style="color: var(--ink-muted)">{{ v.external ? 'External site' : 'Direct booking' }}</span>
        </div>
      </div>
      <NuxtLink
        v-if="v.external"
        v-bind="linkAttrs"
        class="inline-flex items-center gap-1.5 rounded-full border px-3.5 py-2 text-xs font-semibold transition-all hover:bg-[var(--bg-subtle)]"
        style="border-color: var(--border-strong); color: var(--ink)"
      >
        <span>View Event<span class="sr-only">: {{ v.title }} (opens in a new tab)</span></span>
        <i class="bx bx-link-external text-[14px]" aria-hidden="true"></i>
      </NuxtLink>
      <NuxtLink
        v-else
        v-bind="linkAttrs"
        class="inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-semibold text-white transition-all hover:opacity-95 ren-gradient-bg"
      >
        <i class="bx bx-purchase-tag text-[14px]" aria-hidden="true"></i>
        <span>Book Seat<span class="sr-only">: {{ v.title }}</span></span>
      </NuxtLink>
    </div>
  </article>
</template>
