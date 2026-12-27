/** the eight fixed inspection angles. Frozen after Phase A: same pose, lens, clock and game state before and after. */
const lit = { lamps: 1, bloom: 1, door: 1 };
export const VIEWS = {
  front:    { pos: [0, -2.5, 74], at: [0, -6.6, 0], fov: 36, princess: [0, 10.1, 0], ...lit },
  hero:     { pos: [38, 6.5, 66], at: [0, -7.6, 1.5], fov: 34, princess: [2.1, 9.6, .35], ...lit },
  back:     { pos: [-30, 6, -62], at: [0, -6.0, 0], fov: 36, princess: [-6.5, -7.3, 3.6], ...lit },
  side:     { pos: [-74, 0, 10], at: [0, -7.2, 5.0], fov: 36, princess: [-8.6, 2.5, -1.5], ...lit },
  high:     { pos: [23, 40, 37], at: [0, -4.5, 1.5], fov: 36, princess: [2.1, 9.6, .35], ...lit },
  low:      { pos: [19, -27, 52], at: [0, -9.0, 6], fov: 44, princess: [2.1, 9.6, .35], ...lit },
  inside:   { pos: [2.25, 1.72, 4.35], at: [-1.0, 1.72, -2.2], fov: 62, princess: [-1.75, 2.45, .75], ...lit },
  princess: { pos: [1.05, 1.46, 11.45], at: [.0, 1.10, 9.25], fov: 36, princess: [0, 9.2, .42], ...lit },
};
