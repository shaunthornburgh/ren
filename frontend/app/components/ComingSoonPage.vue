<script setup lang="ts">
// Placeholder for Floko nav pages Ren hasn't built yet (Features 28-32).
const props = defineProps<{ title: string; blurb: string }>()
useHead({ title: () => `${props.title} · Ren` })
</script>

<template>
  <section class="ren-hero-wash">
    <div class="max-w-3xl px-4 py-16 mx-auto text-center sm:px-6 sm:py-24">
      <span class="inline-flex items-center gap-1.5 rounded-full bg-white/80 dark:bg-white/10 px-3 py-1 text-xs font-semibold text-brand-purple-dark dark:text-[#d8b4fe]">
        <i class="text-sm bx bx-time" aria-hidden="true"></i>
        Coming soon
      </span>
      <h1 class="mt-4 text-3xl font-extrabold tracking-tight sm:text-4xl">{{ title }}</h1>
      <p class="max-w-xl mx-auto mt-3 text-base leading-relaxed" style="color: var(--ink-secondary)">{{ blurb }}</p>
      <NuxtLink
        to="/"
        class="inline-flex items-center gap-1.5 mt-6 rounded-full px-5 py-2.5 text-sm font-semibold text-white ren-gradient-bg"
      >
        <span>Browse upcoming events</span>
        <i class="text-base bx bx-right-arrow-alt" aria-hidden="true"></i>
      </NuxtLink>
    </div>
  </section>
</template>
