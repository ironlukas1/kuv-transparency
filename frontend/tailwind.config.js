/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          teal: '#5CE0D8',
          'teal-light': '#8AF0EA',
          'teal-dark': '#3BBDB5',
          cream: '#F5EFE0',
          'cream-dark': '#DDD5C4',
          black: '#111111',
          'black-light': '#1A1A1A',
          'black-lighter': '#252525',
          'black-border': '#333333',
        }
      }
    }
  },
  plugins: [],
}