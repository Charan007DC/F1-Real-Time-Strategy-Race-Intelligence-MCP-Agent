/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ['class'],
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // F1 pit wall dark theme
        pitwall: {
          bg:       '#0a0a0f',
          surface:  '#111118',
          card:     '#16161f',
          border:   '#1e1e2e',
          muted:    '#2a2a3a',
          accent:   '#e10600',   // F1 red
          gold:     '#ffd700',
          teal:     '#00d4aa',
          blue:     '#0066ff',
          warning:  '#ff8c00',
          success:  '#00c853',
          danger:   '#ff1744',
        },
        // Tire compound colours
        tire: {
          soft:         '#e8002d',
          medium:       '#ffd700',
          hard:         '#f0f0f0',
          intermediate: '#39b54a',
          wet:          '#0067ff',
        },
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      animation: {
        'pulse-fast': 'pulse 0.8s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'slide-in':   'slideIn 0.3s ease-out',
        'fade-in':    'fadeIn 0.4s ease-out',
      },
      keyframes: {
        slideIn: {
          '0%':   { transform: 'translateX(-10px)', opacity: '0' },
          '100%': { transform: 'translateX(0)',     opacity: '1' },
        },
        fadeIn: {
          '0%':   { opacity: '0' },
          '100%': { opacity: '1' },
        },
      },
    },
  },
  plugins: [],
}
