<script setup lang="ts">
// Page titles read "<page> | Floko Events"; pages without one keep the
// default title from nuxt.config.
const DEFAULT_TITLE = 'Floko Events | UK Business Networking Directory & Fair Ticketing'
useHead({
  titleTemplate: (title?: string) => (title && title !== DEFAULT_TITLE ? `${title} | Floko Events` : DEFAULT_TITLE),
})
</script>

<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>
