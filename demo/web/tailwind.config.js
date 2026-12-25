// Palet dari docs/style_guide.md §B.2
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        base: '#0D1117', panel: '#161B22', line: '#2A313C', ink: '#E6EDF3', muted: '#8B949E',
        warn: '#F5A623', ok: '#2ECC71', crit: '#E74C3C',
      },
      fontFamily: { sans: ['"IBM Plex Sans"', 'system-ui', 'sans-serif'] },
    },
  },
};
