// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-01',
  devtools: { enabled: true },

  modules: ['@nuxtjs/tailwindcss'],

  tailwindcss: {
    cssPath: '~/assets/css/main.css',
    configPath: 'tailwind.config.js',
  },

  runtimeConfig: {
    public: {
      // Overridable via NUXT_PUBLIC_API_BASE. Defaults to the backend exposed
      // by docker-compose on the host (calls are made from the browser).
      apiBase: 'https://re-99ebb4b61d5b498c9f32bf4c70898f28.ecs.us-west-2.on.aws/api/v1',

      // Browser key for Places Autocomplete (organizer form) and the Maps
      // Embed (public event page). Set NUXT_PUBLIC_GOOGLE_MAPS_API_KEY; see
      // .env.example. A Maps browser key is always visible to the client, so
      // it is restricted in Cloud Console by HTTP referrer and by API rather
      // than kept secret. Blank = Places/map features degrade gracefully.
      googleMapsApiKey: process.env.NUXT_PUBLIC_GOOGLE_MAPS_API_KEY || '',
    },
  },

  app: {
    head: {
      htmlAttrs: { lang: 'en' },
      // Page titles become "<page> | Floko Events" via the titleTemplate in app.vue.
      title: 'Floko Events | UK Business Networking Directory & Fair Ticketing',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        {
          name: 'description',
          content:
            'Find local UK business networking events across Exeter, Devon, the South West ' +
            'and online without the hunt. List free or sell direct tickets at 3.5% + 35p.',
        },
        { property: 'og:site_name', content: 'Floko Events' },
        { property: 'og:title', content: 'Floko Events | UK Business Networking Directory & Fair Ticketing' },
        {
          property: 'og:description',
          content:
            'Find local UK business networking events without the hunt. ' +
            'Starting in Exeter & Devon, built for the UK.',
        },
        { property: 'og:type', content: 'website' },
        { property: 'og:locale', content: 'en_GB' },
        { property: 'og:image', content: '/og.png' },
        { name: 'twitter:card', content: 'summary_large_image' },
        { name: 'twitter:title', content: 'Floko Events | UK Business Networking' },
        {
          name: 'twitter:description',
          content: 'Find UK business networking without the hunt. List free or ticket directly for less.',
        },
      ],
      link: [
        { rel: 'icon', type: 'image/png', href: '/brand/floko-events-app-icon.png' },
        { rel: 'apple-touch-icon', href: '/brand/floko-events-app-icon.png' },
        {
          rel: 'stylesheet',
          href: 'https://unpkg.com/boxicons@2.1.4/css/boxicons.min.css',
        },
        // Floko typography: Inter (body) and Plus Jakarta Sans (display).
        { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
        { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' },
        {
          rel: 'stylesheet',
          href: 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap',
        },
      ],
      script: [
        {
          // Apply the persisted colour scheme before paint to avoid a flash.
          innerHTML:
            "(function(){try{var t=localStorage.theme;if(t==='dark'||(!t&&window.matchMedia('(prefers-color-scheme:dark)').matches)){document.documentElement.classList.add('dark')}}catch(e){}})()",
          tagPosition: 'head',
        },
      ],
    },
  },
})
