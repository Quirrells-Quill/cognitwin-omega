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
        background: "var(--background)",
        foreground: "var(--foreground)",
        status: {
          critical: "#ef4444", // red-500
          warning: "#f59e0b", // amber-500
          normal: "#10b981", // emerald-500
          block: "#ef4444",
          escalate: "#eab308",
          allow: "#22c55e",
        }
      },
    },
  },
  plugins: [],
};
export default config;
