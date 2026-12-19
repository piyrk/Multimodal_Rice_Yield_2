/** @type {import('tailwindcss').Config} */
// Green farming redesign (2026-12-19, prototype-approved): fresh leaf
// greens, sun accent, deep green-black ink, brand emerald action.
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
        paper: '#eef7e6',
        leaf: {50:'#f4fbe9',100:'#e6f6cf',200:'#cdecab',300:'#a8dc7d',400:'#7cc24f',500:'#57a52e',600:'#418421',700:'#34681d',800:'#2c541c',900:'#26481a'},
        sun: {300:'#fde68a',400:'#fbbf24',500:'#f59e0b'},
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
