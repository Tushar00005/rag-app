/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f0f5ff',
          100: '#dbe6fe',
          200: '#bcd0fe',
          300: '#8eb1fc',
          400: '#5a89f8',
          500: '#3563f0',
          600: '#2545e4',
          700: '#2135c9',
          800: '#212ea3',
          900: '#212b81',
        },
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
