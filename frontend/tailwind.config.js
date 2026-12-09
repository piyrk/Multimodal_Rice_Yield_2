/** @type {import('tailwindcss').Config} */
// Design system dealt by tasteskill (start.mjs brand) for the client's own
// colours: warm bone paper, deep green-black ink, brand emerald action.
// Type pairing dealt first for software: Host Grotesk + JetBrains Mono.
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Brand green scale (anchored on the product's emerald #047857).
        brand: {
          50: '#ecfdf5',
          100: '#d1fae5',
          200: '#a7f3d0',
          300: '#6ee7b7',
          400: '#34d399',
          500: '#10b981',
          600: '#059669',
          700: '#047857',
          800: '#065f46',
          900: '#064e3b',
          950: '#022c22',
        },
        // Kept as an alias of brand so existing primary-* classes stay on-system.
        primary: {
          50: '#ecfdf5',
          100: '#d1fae5',
          200: '#a7f3d0',
          300: '#6ee7b7',
          400: '#34d399',
          500: '#10b981',
          600: '#059669',
          700: '#047857',
          800: '#065f46',
          900: '#064e3b',
          950: '#022c22',
        },
        ink: {
          DEFAULT: '#1c2a21',
          soft: '#29362d',
          muted: '#5c6a60',
          faint: '#9ea49e',
        },
        paper: '#faf9f6',
      },
      fontFamily: {
        display: ['"Host Grotesk"', 'system-ui', '-apple-system', 'sans-serif'],
        sans: ['"Host Grotesk"', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'monospace'],
      },
      letterSpacing: {
        display: '-0.035em',
        displayxl: '-0.04em',
      },
    },
  },
  plugins: [],
}
