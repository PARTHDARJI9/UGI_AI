/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'sci-fi': {
          bg:     '#020617',
          panel:  'rgba(15, 23, 42, 0.6)',
          cyan:   '#06b6d4',
          blue:   '#3b82f6',
          violet: '#8b5cf6',
          accent: '#00ffff'
        }
      },
      fontFamily: {
        'mono': ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
        'sans': ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'spin-slow':  'spin 12s linear infinite',
      }
    },
  },
  plugins: [],
}
