<script setup lang="ts">
// Port of Floko's SiteFooter, with Floko's exact copy. Links to pages Ren
// hasn't built yet go to "coming soon" placeholders.
const year = new Date().getFullYear()

const directory = [
  { label: 'Browse UK Events', to: '/' },
  { label: 'Groups & Organisations', to: '/groups' },
  { label: 'Networking-Friendly Venues', to: '/venues' },
  { label: 'List an Event (Free)', to: '/dashboard/events/new' },
  { label: 'Friday Digest', to: '/digest' },
  { label: 'About Floko', to: '/about' },
  { label: 'Blog & Insights', to: '/blog' },
  { label: 'Regional B2B Sponsors', to: '/advertise' },
  { label: 'Featured Events & Groups', to: '/advertise#showcases' },
]

// Door check-in lives on each event's dashboard page in Ren.
const organisers = [
  { label: 'Organiser Portal', to: '/dashboard' },
  { label: 'Door Check-In App', to: '/dashboard' },
  { label: 'Sign In', to: '/login' },
  { label: 'Host Admin', to: '/admin' },
]

const hubs = [
  { label: 'Exeter Networking', to: '/exeter' },
  { label: 'Plymouth Networking', to: '/plymouth' },
  { label: 'Devon Networking', to: '/devon' },
]
</script>

<template>
  <footer class="mt-16 border-t" style="background-color: var(--bg-subtle); border-color: var(--border)">
    <div class="max-w-6xl px-4 py-12 mx-auto sm:px-6">
      <div class="grid gap-8 md:grid-cols-4">
        <div class="space-y-3 md:col-span-2">
          <NuxtLink to="/" aria-label="Floko Events home" class="inline-flex items-center">
            <img src="/brand/floko-logo-nav-light.png" alt="Floko Events" width="142" height="36" class="w-auto h-8 dark:hidden" />
            <img src="/brand/floko-logo-nav-dark.png" alt="Floko Events" width="142" height="36" class="hidden w-auto h-8 dark:block" />
          </NuxtLink>
          <p class="max-w-md text-sm leading-relaxed" style="color: var(--ink-secondary)">
            The dedicated UK directory &amp; fair-fee ticketing platform for local business
            networking. Launching across Exeter, Devon &amp; the South West, built for SME
            founders, freelancers, and regional organisers nationwide.
          </p>
          <p class="text-xs" style="color: var(--ink-muted)">
            Free external listings forever · Direct UK ticketing at 3.5% + 35p per paid ticket ·
            Zero forced attendee sign-up walls.
          </p>
        </div>

        <div class="space-y-2.5">
          <h3 class="text-xs font-semibold tracking-wider uppercase" style="color: var(--ink-muted)">Directory</h3>
          <ul class="space-y-2 text-sm">
            <li v-for="l in directory" :key="l.label">
              <NuxtLink :to="l.to" class="hover:underline" style="color: var(--ink-secondary)">{{ l.label }}</NuxtLink>
            </li>
          </ul>
        </div>

        <div class="space-y-2.5">
          <h3 class="text-xs font-semibold tracking-wider uppercase" style="color: var(--ink-muted)">Organisers</h3>
          <ul class="space-y-2 text-sm">
            <li v-for="l in organisers" :key="l.label">
              <NuxtLink :to="l.to" class="hover:underline" style="color: var(--ink-secondary)">{{ l.label }}</NuxtLink>
            </li>
          </ul>

          <h3 class="pt-4 text-xs font-semibold tracking-wider uppercase" style="color: var(--ink-muted)">Local Hubs</h3>
          <ul class="space-y-2 text-sm">
            <li v-for="l in hubs" :key="l.label">
              <NuxtLink :to="l.to" class="hover:underline" style="color: var(--ink-secondary)">{{ l.label }}</NuxtLink>
            </li>
          </ul>
        </div>
      </div>

      <div
        class="flex flex-col gap-2 pt-6 mt-10 text-xs border-t sm:flex-row sm:items-center sm:justify-between"
        style="border-color: var(--border); color: var(--ink-muted)"
      >
        <div class="flex flex-wrap items-center gap-x-4 gap-y-1">
          <p>© {{ year }} Floko Events Ltd · Registered in England &amp; Wales (Company No. 17616803). All times in UK time (Europe/London).</p>
          <NuxtLink to="/terms" class="hover:underline">Terms &amp; Conditions</NuxtLink>
          <NuxtLink to="/privacy" class="hover:underline">Privacy Policy</NuxtLink>
        </div>
      </div>
    </div>
  </footer>
</template>
