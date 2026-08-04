/** Tema: Pure Monochromatic Sci-Fi Terminal (Cyan) */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        "bg-primary": "#03080A",       // Hitam kebiruan sangat gelap (void)
        "bg-secondary": "#061215",     // Latar panel
        "bg-panel": "#0A1D24",         // Hover panel

        /* SEMUA accent diganti 1 warna: Cyber Cyan murni */
        "accent-base": "#00F0FF",
        "accent-dim": "#00F0FF26",     // 15% opacity hexa
        "accent-mid": "#00F0FF66",     // 40% opacity hexa

        "text-primary": "#00F0FF",     // Default text is Cyan
        "text-bright": "#FFFFFF",      // White untuk value angka utama (opsional)
        "text-muted": "#00F0FF80",     // 50% opacity hexa
      },
      fontFamily: {
        'mono': ['"JetBrains Mono"', '"Fira Code"', 'monospace'],
        'sans': ['"JetBrains Mono"', 'monospace'], // Paksa monospace di mana-mana
      },
      boxShadow: {
        'neon': '0 0 10px rgba(0, 240, 255, 0.3), inset 0 0 5px rgba(0, 240, 255, 0.1)',
        'neon-strong': '0 0 20px rgba(0, 240, 255, 0.6), inset 0 0 10px rgba(0, 240, 255, 0.2)',
      },
      backgroundImage: {
        'grid-pattern': 'linear-gradient(to right, rgba(0,240,255,0.05) 1px, transparent 1px), linear-gradient(to bottom, rgba(0,240,255,0.05) 1px, transparent 1px)',
        'scanline': 'linear-gradient(to bottom, rgba(0,240,255,0), rgba(0,240,255,0.05) 50%, rgba(0,240,255,0))',
      },
      animation: {
        'pulse-fast': 'pulse 1s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'scan': 'scan 4s linear infinite',
      },
      keyframes: {
        scan: {
          '0%': { transform: 'translateY(-100%)' },
          '100%': { transform: 'translateY(100vh)' }
        }
      }
    },
  },
  plugins: [],
};
