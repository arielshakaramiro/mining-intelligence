/** Tema: Mining Futuristic Tech / Cyber-Industrial */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        "bg-primary": "#050505",       // Hitam pekat absolut
        "bg-secondary": "#111114",     // Carbon dark
        "bg-panel": "#1A1A1F",         // Slightly lighter untuk panel dalam
        "accent-warn": "#FACC15",      // Yellow Excavator / Neon Yellow
        "accent-active": "#00F0FF",    // Cyber Cyan
        "accent-critical": "#FF3366",  // Crimson Red
        "text-primary": "#F8FAFC",     // White
        "text-muted": "#94A3B8",       // Slate 400
        "border-glow": "rgba(0, 240, 255, 0.3)", // Cyan glow
      },
      fontFamily: {
        'mono': ['"JetBrains Mono"', '"Fira Code"', 'monospace'],
        'sans': ['"Inter"', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        'neon': '0 0 10px rgba(0, 240, 255, 0.2), inset 0 0 5px rgba(0, 240, 255, 0.1)',
        'neon-warn': '0 0 10px rgba(250, 204, 21, 0.2), inset 0 0 5px rgba(250, 204, 21, 0.1)',
        'neon-critical': '0 0 10px rgba(255, 51, 102, 0.2), inset 0 0 5px rgba(255, 51, 102, 0.1)',
      },
      backgroundImage: {
        'grid-pattern': 'linear-gradient(to right, #1f2937 1px, transparent 1px), linear-gradient(to bottom, #1f2937 1px, transparent 1px)',
      }
    },
  },
  plugins: [],
};
