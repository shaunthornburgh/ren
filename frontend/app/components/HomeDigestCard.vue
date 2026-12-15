<template>
  <!-- Port of Floko's NewsletterCard. Visual only until the Friday digest
       (Feature 32) exists: submitting sends and stores nothing. -->
  <section aria-labelledby="digest-heading" class="p-6 rounded-3xl sm:p-8 ren-tint">
    <div class="grid gap-6 lg:grid-cols-12 lg:items-center">
      <div class="space-y-2 lg:col-span-6">
        <div class="inline-flex items-center gap-1.5 rounded-full bg-white/80 dark:bg-white/10 px-3 py-1 text-xs font-semibold text-brand-purple-dark dark:text-[#d8b4fe]">
          <i class="text-sm bx bx-envelope" aria-hidden="true"></i>
          <span>Friday Morning Regional Digest</span>
        </div>
        <h2 id="digest-heading" class="text-2xl font-bold tracking-tight">
          Never miss a local networking event again
        </h2>
        <p class="text-sm leading-relaxed" style="color: var(--ink-secondary)">
          Every Friday morning, we send a quick round-up of the following week's local
          networking events in your area. Pick one region or select multiple areas to receive
          each regional copy.
        </p>
      </div>

      <div class="lg:col-span-6">
        <form class="grid gap-2.5 sm:grid-cols-2" @submit.prevent="onSubmit">
          <div class="sm:col-span-2">
            <DigestRegionSelector v-model="regions" :validation-error="regionError" />
          </div>
          <input
            v-model="firstName"
            type="text"
            placeholder="First name (optional)"
            aria-label="First name"
            class="w-full rounded-xl px-3.5 py-2.5 text-sm ren-input"
          >
          <input
            v-model="email"
            type="email"
            required
            placeholder="Work email address"
            aria-label="Work email address"
            class="w-full rounded-xl px-3.5 py-2.5 text-sm ren-input"
          >
          <button
            type="submit"
            class="sm:col-span-2 w-full rounded-xl px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-opacity hover:opacity-95 ren-gradient-bg"
          >
            {{ regions.length > 1 ? `Send Me ${regions.length} Friday Digests` : 'Send Me Friday Digest' }}
          </button>
          <p class="sm:col-span-2 text-[11px]" style="color: var(--ink-muted)">
            100% opt-in · Unsubscribe in 1 click anytime ·
            <NuxtLink to="/privacy" class="underline hover:text-brand-purple-dark">Privacy Policy</NuxtLink>
          </p>
          <!-- Always rendered so screen readers announce the notice; sr-only while empty keeps the grid gap off. -->
          <p role="status" class="text-xs font-medium sm:col-span-2" :class="{ 'sr-only': !notice }" style="color: var(--ink-secondary)">{{ notice }}</p>
        </form>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
const regions = ref<string[]>(['Exeter & Devon'])
const regionError = ref('')
const firstName = ref('')
const email = ref('')
const notice = ref('')

// Clear the area error as soon as an area is picked again, like Floko.
watch(regions, (next) => {
  if (next.length > 0) regionError.value = ''
})

function onSubmit() {
  if (regions.value.length === 0) {
    regionError.value = 'Please choose at least one area for your Friday Round-Up.'
    return
  }
  firstName.value = ''
  email.value = ''
  notice.value = 'Digest signups open soon — thanks for your interest.'
}
</script>
