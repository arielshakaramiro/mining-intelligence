// Rekaman publik dari Wikimedia Commons (CC BY-SA 4.0), diputar langsung dari server Wikimedia.
// Bukan rekaman tambang yang dipantau sistem ini dan bukan output pipeline di services/.
const BASE = 'https://upload.wikimedia.org/wikipedia/commons/transcoded';
const clip = (dir, name) => `${BASE}/${dir}/${name}/${name}.480p.vp9.webm`;

export const FOOTAGE = [
  {
    id: 'cam_loading', label: 'Truck Loading', author: 'KEmel49',
    src: clip('c/cb', 'Excavator_digging_land_and_loading_truck.webm'),
    page: 'https://commons.wikimedia.org/wiki/File:Excavator_digging_land_and_loading_truck.webm',
  },
  {
    id: 'cam_pit', label: 'Quarry Shovel', author: 'R a mueller',
    src: clip('0/0e', 'Rh40b.webm'),
    page: 'https://commons.wikimedia.org/wiki/File:Rh40b.webm',
  },
  {
    id: 'cam_dig', label: 'Excavation', author: 'KaiKemmann',
    src: clip('c/c9', 'Excavator_loading_a_dump_truck%2C_Oberlech_321%2C_6764_Lech_am_Arlberg%2C_Austria.webm'),
    page: 'https://commons.wikimedia.org/wiki/File:Excavator_loading_a_dump_truck,_Oberlech_321,_6764_Lech_am_Arlberg,_Austria.webm',
  },
];
