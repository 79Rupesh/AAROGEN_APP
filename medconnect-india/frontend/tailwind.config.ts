import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#F5F9FC",
          100: "#E4F2FB",
          200: "#B9DCF5",
          500: "#12B8DC",
          600: "#0756B8",
          700: "#064896",
          800: "#123D50",
          900: "#102B4E",
        },
        teal: {
          50: "#E5F5E2",
          100: "#D5EFCF",
          500: "#45B936",
          600: "#378F2B",
          700: "#2B7021",
        },
        surface: {
          soft: "#F5F9FC",
          mint: "#E5F5E2",
        },
        clinical: {
          normal: "#10b981",
          warning: "#f59e0b",
          critical: "#ef4444",
        }
      },
    },
  },
  plugins: [],
};

export default config;
