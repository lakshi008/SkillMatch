import type { Config } from "tailwindcss";
import animate from "tailwindcss-animate";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    container: { center: true, padding: "1.25rem", screens: { "2xl": "1200px" } },
    extend: {
      colors: {
        ink: { DEFAULT: "#0E1427", 2: "#121A31", 3: "#161F38", 4: "#1D2846" },
        line: "rgba(160, 176, 220, 0.14)",
        fg: { DEFAULT: "#E8ECF7", muted: "#8F9BB9", faint: "#66728F" },
        have: { DEFAULT: "#3ED8C3", soft: "rgba(62, 216, 195, 0.12)" },
        need: { DEFAULT: "#F4B35E", soft: "rgba(244, 179, 94, 0.12)" },
        peri: { DEFAULT: "#7E8CFF", soft: "rgba(126, 140, 255, 0.14)" },
        danger: "#FF7A7A",
      },
      fontFamily: {
        display: ["'Bricolage Grotesque Variable'", "ui-sans-serif", "system-ui", "sans-serif"],
        sans: ["'Figtree Variable'", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      fontSize: {
        // Modular scale (ratio ~1.25) with tightened leading for display sizes
        "display-xl": [
          "clamp(2.6rem, 5.4vw, 4.4rem)",
          { lineHeight: "1.02", letterSpacing: "-0.03em" },
        ],
        "display-lg": [
          "clamp(2rem, 3.6vw, 2.9rem)",
          { lineHeight: "1.08", letterSpacing: "-0.025em" },
        ],
        "display-md": ["1.6rem", { lineHeight: "1.2", letterSpacing: "-0.015em" }],
      },
      borderRadius: { xl: "14px", "2xl": "20px", "3xl": "28px" },
      backgroundImage: {
        brand: "linear-gradient(120deg, #3ED8C3 0%, #7E8CFF 100%)",
      },
      keyframes: {
        shimmer: { "100%": { transform: "translateX(100%)" } },
        "accordion-down": {
          from: { height: "0" },
          to: { height: "var(--radix-accordion-content-height)" },
        },
        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: "0" },
        },
      },
      animation: {
        shimmer: "shimmer 1.6s infinite",
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
      },
    },
  },
  plugins: [animate],
};

export default config;
