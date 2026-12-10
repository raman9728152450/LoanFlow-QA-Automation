/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#071a2c',
          900: '#0b2238',
          800: '#123653',
          700: '#1d4b68',
        },
        mint: {
          50: '#eefbf5',
          100: '#d8f6e8',
          500: '#38b87c',
          600: '#229866',
        },
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        card: '0 12px 40px rgba(11, 34, 56, 0.07)',
      },
    },
  },
  plugins: [],
}
