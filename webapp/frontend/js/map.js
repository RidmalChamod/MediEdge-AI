/* Drawing the real map: main roads and towers from the simulation, in metres (window.MAP from /api/network/map).
   px = metres per pixel on the screen, so that lines and signs keep their size. */
function boxOf(points, ratio, pad) {
  const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
  let x = Math.min(...xs) - pad, y = Math.min(...ys) - pad, w = Math.max(...xs) + pad - x, h = Math.max(...ys) + pad - y;
  if (w / h < ratio) { x -= (h * ratio - w) / 2; w = h * ratio; } else { y -= (w / ratio - h) / 2; h = w / ratio; }
  return [x, y, w, h].map(Math.round);
}
function roadsSvg([x, y, w, h], px) {
  const inside = p => p[0] >= x && p[0] <= x + w && p[1] >= y && p[1] <= y + h;
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="var(--bg)"/><g fill="none" stroke="var(--line)" stroke-linecap="round" stroke-linejoin="round">${MAP.roads.filter(r => r[1].some(inside)).map(([k, pts]) =>
    `<polyline points="${pts.map(p => p.join(",")).join(" ")}" stroke-width="${[5, 4.5, 3.5, 2.5][k] * px}"/>`).join("")}</g>`;
}
const hospSvg = (p, px) => `<g transform="translate(${p[0]},${p[1]}) scale(${px})"><rect x="-11" y="-11" width="22" height="22" rx="5" fill="var(--red)"/><rect x="-2.5" y="-7.5" width="5" height="15" fill="#fff"/><rect x="-7.5" y="-2.5" width="15" height="5" fill="#fff"/></g>`;
const ambSvg = (p, px) => `<g transform="translate(${p[0]},${p[1]}) scale(${px})"><rect x="-14" y="-10" width="28" height="20" rx="5" fill="var(--ink)" stroke="var(--bg)" stroke-width="2"/><rect x="-2.5" y="-6" width="5" height="12" fill="var(--red)"/><rect x="-6" y="-2.5" width="12" height="5" fill="var(--red)"/></g>`;
