/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        serif: ['"Cormorant Garamond"', "Georgia", "serif"],
        sans: ['"Inter"', "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "monospace"],
      },
      colors: {
        charcoal: {
          950: "#100F0E",
          900: "#171513",
          800: "#211E1B",
          700: "#2C2824",
          600: "#3D3731",
        },
        ivory: {
          50: "#FFFDF9",
          100: "#F7F3EB",
          200: "#EDE5D6",
          300: "#D6CFC2",
          400: "#B8AFA3",
        },
        gold: {
          400: "#D9B973",
          500: "#C8A45D",
          600: "#A6823B",
          700: "#84652A",
        },
        burgundy: {
          500: "#9E3746",
          600: "#7D2935",
          700: "#5E1E27",
        },
        bronze: {
          400: "#A88961",
          500: "#8C6D46",
          600: "#6E5434",
        },
      },
    },
  },
  plugins: [],
};
