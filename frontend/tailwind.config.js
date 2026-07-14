/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        safe: '#3B6D11',
        suspicious: '#F59E0B',
        phishing: '#A32D2D',
      },
    },
  },
  plugins: [],
}
