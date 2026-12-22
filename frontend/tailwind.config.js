const c = (name) => `rgb(var(--c-${name}) / <alpha-value>)`;

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: c("bg"),
        panel: c("panel"),
        subtle: c("subtle"),
        line: c("line"),
        text: c("text"),
        muted: c("muted"),
        accent: c("accent"),
        "accent-ink": c("accent-ink"),
        paper: c("paper"),
        "paper-text": c("paper-text"),
        ok: c("ok"),
        warn: c("warn"),
        err: c("err"),
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "system-ui", "sans-serif"],
        serif: ['"Source Serif 4"', "Georgia", "serif"],
      },
    },
  },
  plugins: [],
};
