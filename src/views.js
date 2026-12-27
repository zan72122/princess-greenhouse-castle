/** the eight fixed inspection angles. Frozen after Phase A: same pose, lens, clock and game state before and after. */
const lit = { lamps: 1, bloom: 1, door: 1 };
export const VIEWS = {
  front:    { pos: [0, -3.5, 66], at: [0, -6.2, 0], fov: 36, princess: [0, 10.1, 0], ...lit },
  hero:     { pos: [35.5, 6.5, 46], at: [.6, -4.6, 1.5], fov: 35, princess: [2.1, 9.6, .35], ...lit },
  back:     { pos: [-27, 5, -52], at: [0, -5.2, 0], fov: 36, princess: [-6.5, -7.3, 3.6], ...lit },
  side:     { pos: [-64, -1, 9], at: [0, -7.2, 4.5], fov: 36, princess: [-8.6, 2.5, -1.5], ...lit },
  high:     { pos: [21, 36, 33], at: [0, -4.5, 1.5], fov: 36, princess: [2.1, 9.6, .35], ...lit },
  low:      { pos: [17, -25, 47], at: [1, -7.5, 8], fov: 44, princess: [2.1, 9.6, .35], ...lit },
  inside:   { pos: [2.25, 1.72, 4.35], at: [-1.0, 1.72, -2.2], fov: 62, princess: [-1.75, 2.45, .75], ...lit },
  princess: { pos: [1.35, 1.52, 11.55], at: [.02, 1.18, 9.25], fov: 34, princess: [0, 9.2, .5], ...lit },
};
