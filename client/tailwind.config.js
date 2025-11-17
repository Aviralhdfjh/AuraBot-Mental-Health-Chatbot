/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Poppins', 'sans-serif'],
      },
      colors: {
        primary: '#14b8a6', // Teal
        'primary-hover': '#0d9488',
        'user-bubble': '#0e7490', // Darker Cyan
        'bot-bubble': '#f0f9ff', // Light blue tint
        'bot-bubble-dark': '#374151',
        background: '#f8fafc',
        'background-dark': '#111827',
        'header-dark': '#1f2937',
        'footer-dark': '#1f2937',
        'input-dark': '#374151',
        'input-border': '#e2e8f0', // Light gray border
        'input-border-dark': '#4b5563', // Dark gray border
      },
      animation: {
        'fadeIn': 'fadeIn 0.3s ease-in-out',
        'slideIn': 'slideIn 0.3s ease-out',
        'bounce-gentle': 'bounce-gentle 0.6s ease-in-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(-10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideIn: {
          '0%': { transform: 'translateX(100%)' },
          '100%': { transform: 'translateX(0)' },
        },
        'bounce-gentle': {
          '0%, 100%': { transform: 'scale(1)' },
          '50%': { transform: 'scale(1.1)' },
        },
      },
    },
  },
  plugins: [],
}
