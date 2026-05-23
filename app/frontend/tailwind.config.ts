import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#08080B",
        canvas: "#0B0B10",
        onyx: "#111118",
        graphite: "#171821",
        veil: "#23242F",
        seam: "#2C2D3A",
        bone: "#F2EBDD",
        bonedim: "#C9C2B5",
        mist: "#8A8A98",
        smoke: "#5C5C6A",
        amber: "#5BA341",
        amberdeep: "#2F6B3C",
        ember: "#74B85E",
        jade: "#B8E3A0",
        jadedeep: "#74B85E",
        crimson: "#E8556B",

        // legacy aliases (used by some components)
        bg: "#0B0B10",
        panel: "#111118",
        border: "#23242F",
        accent: "#5BA341",
        accentDim: "#2F6B3C",
        muted: "#8A8A98",
      },
      fontFamily: {
        display: ['var(--font-display)', 'Georgia', 'serif'],
        sans: ['var(--font-sans)', 'system-ui', 'sans-serif'],
        mono: ['var(--font-mono)', 'ui-monospace', 'monospace'],
      },
      letterSpacing: {
        ultratight: '-0.04em',
        tightish: '-0.02em',
        widest2: '0.32em',
      },
      boxShadow: {
        glow: '0 0 0 1px rgba(233,177,75,0.18), 0 24px 60px -20px rgba(233,177,75,0.18)',
        carve: 'inset 0 1px 0 rgba(242,235,221,0.04), 0 30px 80px -40px rgba(0,0,0,0.8)',
        seam: '0 1px 0 rgba(242,235,221,0.06)',
      },
      keyframes: {
        floatA: {
          '0%,100%': { transform: 'translate3d(0,0,0) scale(1)' },
          '50%': { transform: 'translate3d(40px,-30px,0) scale(1.08)' },
        },
        floatB: {
          '0%,100%': { transform: 'translate3d(0,0,0) scale(1)' },
          '50%': { transform: 'translate3d(-50px,40px,0) scale(0.92)' },
        },
        floatC: {
          '0%,100%': { transform: 'translate3d(0,0,0) scale(1)' },
          '50%': { transform: 'translate3d(30px,50px,0) scale(1.05)' },
        },
        riseIn: {
          '0%': { opacity: '0', transform: 'translateY(18px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        marquee: {
          '0%': { transform: 'translateX(0)' },
          '100%': { transform: 'translateX(-50%)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        countup: {
          '0%': { opacity: '0', transform: 'translateY(8px) scale(0.96)' },
          '100%': { opacity: '1', transform: 'translateY(0) scale(1)' },
        },
        breathe: {
          '0%,100%': { opacity: '0.55' },
          '50%': { opacity: '0.85' },
        },
      },
      animation: {
        floatA: 'floatA 22s ease-in-out infinite',
        floatB: 'floatB 28s ease-in-out infinite',
        floatC: 'floatC 34s ease-in-out infinite',
        riseIn: 'riseIn 0.9s cubic-bezier(0.2,0.7,0.1,1) both',
        fadeIn: 'fadeIn 1.2s ease-out both',
        marquee: 'marquee 40s linear infinite',
        shimmer: 'shimmer 3s linear infinite',
        countup: 'countup 0.8s cubic-bezier(0.2,0.7,0.1,1) both',
        breathe: 'breathe 6s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};

export default config;
