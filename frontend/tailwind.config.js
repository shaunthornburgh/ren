/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    './app/**/*.{vue,js,ts}',
    './app.vue',
    './error.vue',
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['var(--font-sans)', 'Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        // Brand palette; the variable-backed entries follow light/dark mode.
        brand: {
          purple: '#8b2cf5',
          'purple-dark': '#741de0',
          magenta: '#d93879',
          surface: 'var(--bg-surface)',
          subtle: 'var(--bg-subtle)',
          border: 'var(--border)',
          ink: 'var(--ink)',
          muted: 'var(--ink-muted)',
        },
      },
      boxShadow: {
        brand: '0 8px 24px rgba(107, 33, 168, 0.08)',
        'brand-lg': '0 16px 40px rgba(17, 24, 39, 0.12)',
      },
    },
  },
  plugins: [],
}
