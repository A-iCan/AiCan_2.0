/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
    "./App.tsx",
    "./components/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'royal-blue': '#1a237e',
        'navy-blue': '#283593',
        'gold-accent': '#ffd700',
        'light-slate': '#e2e8f0',
        'white-smoke': '#f5f5f5',
      },
    },
  },
  plugins: [],
}

