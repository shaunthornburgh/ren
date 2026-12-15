<script setup lang="ts">
// Port of Floko's SiteFooter. Ren wordmark instead of the Floko logo, and
// Ren-true wording where Floko's makes fee or company claims. Links to pages
// Ren hasn't built yet go to "coming soon" placeholders.
const year = new Date().getFullYear()

const directory = [
  { label: 'Browse UK Events', to: '/' },
  { label: 'Groups & Organisations', to: '/groups' },
  { label: 'Networking-Friendly Venues', to: '/venues' },
  { label: 'List an Event (Free)', to: '/dashboard/events/new' },
  { label: 'Friday Digest', to: '/digest' },
  { label: 'About Ren', to: '/about' },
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
          <NuxtLink to="/" aria-label="Ren home" class="inline-flex items-center gap-2.5 text-xl font-bold">
            <span class="flex items-center justify-center w-8 h-8 text-white rounded-lg ren-gradient-bg">
              <svg xmlns="http://www.w3.org/2000/svg" class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 5v2m0 4v2m0 4v2M5 5a2 2 0 00-2 2v3a2 2 0 110 4v3a2 2 0 002 2h14a2 2 0 002-2v-3a2 2 0 110-4V7a2 2 0 00-2-2H5z" /></svg>
            </span>
            <span>ren</span>
          </NuxtLink>
          <p class="max-w-md text-sm leading-relaxed" style="color: var(--ink-secondary)">
            The dedicated UK directory &amp; ticketing platform for local business
            networking. Launching across Exeter, Devon &amp; the South West, built for SME
            founders, freelancers, and regional organisers nationwide.
          </p>
          <p class="text-xs" style="color: var(--ink-muted)">
            £0 to list · Stripe checkout with QR check-in · Free events stay free.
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
          <p>© {{ year }} Ren · All times in UK time (Europe/London).</p>
          <NuxtLink to="/terms" class="hover:underline">Terms &amp; Conditions</NuxtLink>
          <NuxtLink to="/privacy" class="hover:underline">Privacy Policy</NuxtLink>
        </div>
      </div>
    </div>
  </footer>
</template>
