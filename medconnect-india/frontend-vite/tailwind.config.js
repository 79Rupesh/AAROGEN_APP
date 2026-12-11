/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        aarogen: {
          blue: "#0756B8",
          "blue-hover": "#054799",
          cyan: "#12B8DC",
          green: "#45B936",
          navy: "#102B4E",
          bg: "#F5F9FC",
          surface: "#FFFFFF",
          "surface-muted": "#EEF5F9",
          ink: "#172B36",
          muted: "#647782",
          border: "#D9E4E9",
        },
      },
      fontFamily: {
        sans: ['"Inter"', '"Plus Jakarta Sans"', "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
