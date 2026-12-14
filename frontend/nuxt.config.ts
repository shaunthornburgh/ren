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
      title: 'Ren — Discover & book event tickets',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        {
          name: 'description',
          content:
            'Ren is the easiest way to discover events and book tickets — ' +
            'concerts, festivals, conferences and more.',
        },
      ],
      link: [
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
