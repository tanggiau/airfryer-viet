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
        primary: {
          DEFAULT: "#F97316",
          hover: "#EA580C",
          soft: "#FFF7ED",
        },
        charcoal: "#202124",
        cream: "#FAFAF8",
        sage: {
          DEFAULT: "#65A66F",
          soft: "#ECFDF3",
        },
      },
      fontFamily: {
        sans: ["var(--font-be-vietnam)", "Inter", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
