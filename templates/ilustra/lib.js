// Biblioteca de dibujos (se ejecuta dentro del navegador). Ver templates/ilustrado.js para el uso.
// Todas las piezas tienen su origen en la BASE CENTRADA (los pies): x,y = donde se apoya.
const INK = '#1B1526', W = '#FFFFFF', CREMA = '#FFF6E3';
const PAL = {
  amarillo: { bg: '#FFC928', rayo: '#FFD95C', piso: '#F29F05', marca: '#FF4F5E', marcaTxt: '#fff' },
  coral:    { bg: '#FF6B5E', rayo: '#FF8175', piso: '#D9433B', marca: '#FFD93B', marcaTxt: INK },
  menta:    { bg: '#3FD6A8', rayo: '#63E2BB', piso: '#1FA67E', marca: '#FFD93B', marcaTxt: INK },
  lila:     { bg: '#A78BFA', rayo: '#B8A1FC', piso: '#7C5CE0', marca: '#FFD93B', marcaTxt: INK },
  celeste:  { bg: '#4CC3FF', rayo: '#74D1FF', piso: '#1E93D6', marca: '#FFD93B', marcaTxt: INK },
  rosa:     { bg: '#FF8FC2', rayo: '#FFA6CF', piso: '#E05E9B', marca: '#5B3DF5', marcaTxt: '#fff' },
  noche:    { bg: '#2B2360', rayo: '#352B73', piso: '#1C1645', marca: '#FFD93B', marcaTxt: INK, claro: true },
};
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const _cv = document.createElement('canvas').getContext('2d');
const F = { titulo: '"Lilita One"', cuerpo: 'Nunito', comic: 'Bangers', codigo: '"DejaVu Sans Mono"' };
const PESO = { titulo: 400, cuerpo: 900, comic: 400, codigo: 700 };
function ancho(t, size, f = 'cuerpo') { _cv.font = `${PESO[f]} ${size}px ${F[f]}`; return _cv.measureText(t).width; }
function partir(t, size, max, f) {
  const out = [];
  for (const par of String(t).split('\n')) {
    let l = '';
    for (const w of par.split(' ')) { const n = l ? l + ' ' + w : w; if (l && ancho(n, size, f) > max) { out.push(l); l = w; } else l = n; }
    out.push(l);
  }
  return out;
}
// Bloque de texto centrado en (x,y)
function texto(t, x, y, { size = 34, f = 'cuerpo', fill = INK, max = 9999, lh = 1.16, anchor = 'middle', borde = 0, bordeColor = INK } = {}) {
  const ls = partir(t, size, max, f), H = ls.length * size * lh;
  const st = borde ? `stroke="${bordeColor}" stroke-width="${borde}" stroke-linejoin="round" paint-order="stroke"` : '';
  const s = ls.map((l, i) => `<text class="t" x="${x}" y="${y - H / 2 + size * lh * (i + .5) + size * .35}" text-anchor="${anchor}" font-family='${F[f]}' font-weight="${PESO[f]}" font-size="${size}" fill="${fill}" xml:space="preserve" ${st}>${esc(l)}</text>`).join('');
  return { s, h: H, w: Math.max(...ls.map(l => ancho(l, size, f))) };
}
const st = (w = 7) => `stroke="${INK}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"`;
const rr = (x, y, w, h, r, fill, sw = 7, extra = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" ${sw ? st(sw) : ''} ${extra}/>`;
const el = (x, y, a, b, fill, sw = 7, extra = '') => `<ellipse cx="${x}" cy="${y}" rx="${a}" ry="${b}" fill="${fill}" ${sw ? st(sw) : ''} ${extra}/>`;
const p = (d, fill = 'none', sw = 7, extra = '') => `<path d="${d}" fill="${fill}" ${sw ? st(sw) : ''} ${extra}/>`;
const sombra = (a = 110) => `<ellipse cx="0" cy="0" rx="${a}" ry="${a * .16}" fill="${INK}" opacity=".22"/>`;

// ---------- Caras ----------
function cara(m, y = 0, k = 1) {
  const ojo = (px = 0, py = 0, ry = 25) => [-34, 34].map(x => el(x, y - 4, 20, ry, W, 5) + `<circle cx="${x + px}" cy="${y - 4 + py}" r="9" fill="${INK}"/><circle cx="${x + px + 3}" cy="${y - 8 + py}" r="3" fill="#fff"/>`).join('');
  const ceja = (a, b, c = a, d = b) => p(`M-56 ${y - 42 + a} L-18 ${y - 42 + b}`, 'none', 9) + p(`M56 ${y - 42 + c} L18 ${y - 42 + d}`, 'none', 9);
  const boca = {
    feliz: p(`M-30 ${y + 34} Q0 ${y + 76} 30 ${y + 34} Z`, '#8E1F3B', 6) + `<path d="M-14 ${y + 53} Q0 ${y + 45} 14 ${y + 53} Q0 ${y + 62} -14 ${y + 53}" fill="#FF7A8A"/>`,
    grito: el(0, y + 50, 25, 27, '#8E1F3B', 6) + el(0, y + 63, 14, 9, '#FF7A8A', 0),
    plana: p(`M-22 ${y + 46} L22 ${y + 46}`, 'none', 7),
    triste: p(`M-24 ${y + 56} Q0 ${y + 34} 24 ${y + 56}`, 'none', 7),
    lado: p(`M-20 ${y + 50} Q6 ${y + 52} 26 ${y + 36}`, 'none', 7),
    onda: p(`M-30 ${y + 48} q8 -14 15 0 t15 0 t15 0 t15 0`, 'none', 6),
    dientes: rr(-32, y + 32, 64, 28, 12, W, 6) + p(`M-11 ${y + 33} V${y + 59} M11 ${y + 33} V${y + 59} M-31 ${y + 46} H31`, 'none', 3),
  };
  const sudor = p(`M88 ${y - 40} q16 24 0 32 q-16 -8 0 -32Z`, '#7FDBFF', 5);
  switch (m) {
    case 'panico': return ojo(0, 0, 30).replace(/r="9"/g, 'r="6"') + ceja(-8, -20) + boca.grito + sudor;
    case 'confundido': return ojo(5, -5) + ceja(0, 0, -20, -14) + boca.onda;
    case 'cansado': return ojo(0, 8, 18) + p(`M-54 ${y - 8} H-14 M14 ${y - 8} H54`, 'none', 8) + `<path d="M-50 ${y + 24} q16 9 32 0 M18 ${y + 24} q16 9 32 0" fill="none" stroke="${INK}" stroke-width="4" opacity=".45"/>` + boca.triste;
    case 'enojado': return ojo(0, 2, 20) + ceja(-8, 12) + boca.dientes;
    case 'sospecha': return ojo(9, 2, 13) + ceja(8, 8, -16, -4) + boca.lado;
    case 'triste': return ojo(0, 6) + ceja(4, -14) + boca.triste;
    case 'nervioso': return ojo(-8, 0, 25) + ceja(-4, -16) + boca.dientes + sudor;
    case 'dormido': return p(`M-52 ${y} q18 16 36 0 M16 ${y} q18 16 36 0`, 'none', 7) + el(0, y + 46, 11, 13, '#8E1F3B', 5);
    default: return ojo() + ceja(-6, -10) + boca.feliz;
  }
}
// ---------- Personaje ----------
const PIEL = { a: '#F7C59F', b: '#D99A6C', c: '#A86B43', d: '#FFDCC0' };
const BRAZO = { // codo y mano, lado derecho (el izquierdo es espejo)
  abajo: [[112, -176], [98, -112]], arriba: [[142, -290], [128, -400]], cabeza: [[156, -300], [92, -392]],
  senala: [[128, -200], [186, -262]], cadera: [[146, -186], [76, -132]], barbilla: [[118, -166], [34, -262]],
  frente: [[108, -168], [44, -176]], saluda: [[136, -236], [168, -350]], encoge: [[122, -170], [172, -218]],
};
const PELO = {
  corto: [ '', c => p('M-92 -350 Q-104 -452 0 -452 Q104 -452 92 -350 Q84 -398 46 -404 Q-10 -396 -44 -410 Q-84 -398 -92 -350Z', c) ],
  copete: [ '', c => p('M-92 -346 Q-112 -440 -34 -446 Q-10 -486 44 -462 Q112 -452 92 -346 Q82 -392 58 -404 Q0 -380 -52 -412 Q-86 -392 -92 -346Z', c) ],
  rizos: [ '', c => p('M-96 -342 q-24 -22 -4 -44 q-14 -34 22 -44 q6 -34 42 -28 q22 -28 50 -4 q38 -10 44 26 q34 12 20 46 q20 24 -4 46 q-4 -44 -34 -58 q-50 14 -92 0 q-36 14 -44 60Z', c) ],
  largo: [ c => p('M-98 -350 Q-112 -462 0 -462 Q112 -462 98 -350 Q124 -250 96 -218 L-96 -218 Q-124 -250 -98 -350Z', c), c => p('M-92 -340 Q-100 -452 0 -452 Q100 -452 92 -340 Q84 -396 24 -412 Q-60 -396 -92 -340Z', c) ],
  mono: [ c => el(0, -462, 40, 36, c), c => p('M-92 -344 Q-104 -450 0 -450 Q104 -450 92 -344 Q82 -398 0 -406 Q-82 -398 -92 -344Z', c) ],
  gorro: [ '', c => p('M-96 -372 Q-96 -470 0 -470 Q96 -470 96 -372Z', c) + rr(-104, -394, 208, 36, 16, c) + el(0, -474, 20, 20, W) ],
};
function persona(o) {
  const piel = PIEL[o.piel] || PIEL.a, ropa = o.ropa || '#5B3DF5', pelo = o.pelo || 'copete', cp = o.colorPelo || '#3B2417';
  const [atras, frente] = PELO[pelo] || PELO.copete;
  const brazo = (pose, lado) => {
    const [[ex, ey], [hx, hy]] = BRAZO[pose] || BRAZO.abajo; const s = lado;
    const d = `M${70 * s} -222 Q${ex * s} ${ey} ${hx * s} ${hy}`;
    return `<path d="${d}" fill="none" stroke="${INK}" stroke-width="54" stroke-linecap="round"/><path d="${d}" fill="none" stroke="${ropa}" stroke-width="40" stroke-linecap="round"/>` + el(hx * s, hy, 23, 23, piel, 7) ;
  };
  const izq = o.izq || o.brazos || 'abajo', der = o.der || o.brazos || 'abajo';
  const encima = q => ['cabeza', 'barbilla', 'frente'].includes(q);
  let s = '';
  if (!o.busto) s += sombra(105) + rr(-56, -112, 50, 96, 14, '#2F3B69') + rr(6, -112, 50, 96, 14, '#2F3B69') + p('M-66 -4 q-4 -30 28 -30 h34 v30Z', W) + p('M66 -4 q4 -30 -28 -30 h-34 v30Z', W);
  if (typeof atras === 'function') s += atras(cp);
  if (!encima(izq)) s += brazo(izq, -1);
  if (!encima(der)) s += brazo(der, 1);
  s += p('M-82 -96 L-84 -214 Q-80 -262 -34 -264 L34 -264 Q80 -262 84 -214 L82 -96 Q0 -80 -82 -96Z', ropa);
  s += p('M-34 -264 Q0 -226 34 -264', 'none', 7) + p('M-14 -240 v34 M14 -240 v34', 'none', 4) + p('M-44 -148 h88 l8 44 M-44 -148 l-8 44', 'none', 5);
  s += el(-92, -342, 17, 21, piel) + el(92, -342, 17, 21, piel);
  s += p('M-92 -356 Q-92 -444 0 -444 Q92 -444 92 -356 Q92 -256 0 -254 Q-92 -256 -92 -356Z', piel);
  s += el(-58, -312, 14, 9, '#FF6B5E', 0, 'opacity=".4"') + el(58, -312, 14, 9, '#FF6B5E', 0, 'opacity=".4"');
  s += cara(o.animo, -344);
  if (o.barba) s += p('M-90 -330 Q-84 -238 0 -236 Q84 -238 90 -330 Q60 -300 40 -318 Q0 -334 -40 -318 Q-60 -300 -90 -330Z', cp) + rr(-20, -304, 40, 12, 6, '#8E1F3B', 4);
  s += frente(cp);
  if (o.lentes) s += rr(-62, -376, 54, 54, 20, 'rgba(255,255,255,.18)', 8) + rr(8, -376, 54, 54, 20, 'rgba(255,255,255,.18)', 8) + p('M-8 -354 H8', 'none', 8);
  if (o.audifonos) s += p('M-98 -346 Q-104 -474 0 -474 Q104 -474 98 -346', 'none', 14) + rr(-120, -378, 34, 66, 15, '#FF4F5E') + rr(86, -378, 34, 66, 15, '#FF4F5E');
  if (encima(izq)) s += brazo(izq, -1);
  if (encima(der)) s += brazo(der, 1);
  return s;
}
// ---------- Robot (la IA) ----------
function robot(o) {
  const c = o.color || '#FF8A3D', cl = '#FFB27A', m = o.animo || 'feliz', L = '#7CFFCB';
  const ojos = {
    feliz: `<path d="M-46 -276 q18 -26 36 0 M10 -276 q18 -26 36 0" fill="none" stroke="${L}" stroke-width="11" stroke-linecap="round"/><path d="M-24 -246 q24 20 48 0" fill="none" stroke="${L}" stroke-width="8" stroke-linecap="round"/>`,
    seguro: `<path d="M-60 -300 H60 L54 -266 Q32 -254 12 -268 L0 -290 L-12 -268 Q-32 -254 -54 -266Z" fill="#fff"/><path d="M-22 -240 q24 14 44 -8" fill="none" stroke="${L}" stroke-width="8" stroke-linecap="round"/>`,
    duda: `<circle cx="-28" cy="-280" r="13" fill="${L}"/><rect x="14" y="-286" width="32" height="10" rx="5" fill="${L}"/><path d="M-22 -244 q11 -12 22 0 t22 0" fill="none" stroke="${L}" stroke-width="7" stroke-linecap="round"/>`,
    error: `<path d="M-42 -294 l24 24 m0 -24 l-24 24 M18 -294 l24 24 m0 -24 l-24 24" stroke="#FF6B7A" stroke-width="10" stroke-linecap="round"/><path d="M-22 -240 q22 -18 44 0" fill="none" stroke="#FF6B7A" stroke-width="8" stroke-linecap="round"/>`,
  }[m];
  const braz = (pose, s) => {
    const [ex, ey, hx, hy] = { abajo: [118, -120, 112, -76], arriba: [138, -190, 134, -268], pulgar: [140, -120, 160, -190], ofrece: [130, -110, 176, -140] }[pose] || [118, -120, 112, -76];
    const d = `M${66 * s} -160 Q${ex * s} ${ey} ${hx * s} ${hy}`;
    return `<path d="${d}" fill="none" stroke="${INK}" stroke-width="30"/><path d="${d}" fill="none" stroke="#C9CFDD" stroke-width="17" stroke-dasharray="9 5"/>` + (pose === 'pulgar' ? rr(hx * s - 11, hy - 48, 22, 40, 11, c) : '') + el(hx * s, hy, 24, 22, c);
  };
  return sombra(100) + rr(-52, -50, 34, 40, 6, '#C9CFDD') + rr(18, -50, 34, 40, 6, '#C9CFDD') + p('M-66 -2 q0 -28 32 -28 h22 v28Z', c) + p('M66 -2 q0 -28 -32 -28 h-22 v28Z', c)
    + braz(o.izq || o.brazos || 'abajo', -1) + braz(o.der || o.brazos || 'abajo', 1)
    + p('M-70 -190 H70 L58 -56 Q0 -40 -58 -56Z', c) + rr(-34, -156, 68, 54, 12, W, 6) + `<path d="M0 -114 l-16 -14 q-8 -14 4 -18 q8 -2 12 7 q4 -9 12 -7 q12 4 4 18Z" fill="#FF4F5E"/>`
    + rr(-20, -212, 40, 26, 4, '#C9CFDD') + p('M0 -330 V-368', 'none', 9) + el(0, -380, 17, 17, '#FFD93B')
    + rr(-112, -298, 24, 54, 9, '#C9CFDD') + rr(88, -298, 24, 54, 9, '#C9CFDD')
    + p('M-96 -318 Q-94 -334 -78 -334 H78 Q94 -334 96 -318 L88 -218 Q86 -204 72 -204 H-72 Q-86 -204 -88 -218Z', c) + `<path d="M-80 -322 H40" stroke="${cl}" stroke-width="8" stroke-linecap="round"/>`
    + rr(-76, -312, 152, 92, 22, INK, 0) + ojos;
}
// ---------- Servidor ----------
function servidor(o) {
  const m = o.animo || 'feliz', c = o.color || '#8FA3C7', on = m === 'error' || m === 'panico' ? '#FF4F5E' : m === 'dormido' ? '#6B7690' : '#3FE08F';
  const fila = y => rr(-94, y, 188, 58, 10, '#53648A', 6) + [0, 1, 2].map(i => `<circle cx="${-68 + i * 24}" cy="${y + 29}" r="8" fill="${i === 1 ? '#FFD93B' : on}"/>`).join('') + p(`M10 ${y + 20} H74 M10 ${y + 38} H74`, 'none', 5);
  return sombra(120) + rr(-84, -26, 36, 24, 6, INK, 0) + rr(48, -26, 36, 24, 6, INK, 0) + rr(-116, -404, 232, 384, 22, c) + `<path d="M-100 -386 V-44" stroke="#fff" stroke-width="7" opacity=".5" stroke-linecap="round"/>`
    + fila(-388) + rr(-94, -318, 188, 142, 18, '#DDE6F7', 6) + `<g transform="translate(0,-252) scale(.92)">${cara(m, 0)}</g>` + fila(-164) + fila(-94);
}
// ---------- Reproductor de música ----------
function reproductor(o) {
  return sombra(110) + rr(-112, -372, 224, 366, 40, o.color || '#FF8A3D') + rr(-88, -346, 176, 176, 20, '#DFF6FF', 6) + `<g transform="translate(0,-262) scale(.95)">${cara(o.animo || 'panico', 0)}</g>`
    + el(-62, -96, 24, 24, W, 6) + el(62, -96, 24, 24, W, 6) + el(0, -90, 34, 34, '#FFD93B', 6) + `<path d="M-9 -106 L17 -90 L-9 -74Z M-54 -106 L-70 -96 L-54 -86Z M54 -106 L70 -96 L54 -86Z" fill="${INK}"/>` + p('M-34 -34 H34', 'none', 8);
}
// ---------- Objetos ----------
const COD = ['#FF7A8A', '#7CFFCB', '#FFD93B', '#74D1FF'];
const lineasCodigo = (x, y, w, n, h = 18) => Array.from({ length: n }, (_, i) => { const a = [.5, .8, .65, .35, .7][i % 5] * w, s = [0, 18, 18, 36, 0][i % 5]; return `<rect x="${x + s}" y="${y + i * h * 1.55}" width="${Math.min(a, w - s)}" height="${h * .55}" rx="4" fill="${COD[i % 4]}"/>`; }).join('');
const OBJ = {
  persona, robot, servidor, reproductor,
  monitor: o => rr(-22, -60, 44, 48, 4, '#9AA6BF') + rr(-74, -18, 148, 16, 8, '#9AA6BF') + rr(-150, -258, 300, 204, 18, '#3A3F5C') + rr(-132, -240, 264, 168, 8, INK, 0) + (o.text ? texto(o.text, 0, -156, { size: o.size || 38, f: 'codigo', fill: o.colorTexto || '#7CFFCB', max: 250 }).s : lineasCodigo(-114, -222, 226, 5, 20)),
  laptop: o => rr(-120, -172, 240, 158, 14, '#3A3F5C') + rr(-104, -156, 208, 124, 6, INK, 0) + (o.text ? texto(o.text, 0, -94, { size: o.size || 30, f: 'codigo', fill: o.colorTexto || '#7CFFCB', max: 196 }).s : lineasCodigo(-90, -142, 180, 4, 17)) + p('M-146 -18 H146 L132 0 H-132Z', '#C9CFDD'),
  laptopAtras: () => p('M-104 -150 Q-104 -164 -90 -164 H90 Q104 -164 104 -150 L112 -12 H-112Z', '#C9CFDD') + el(0, -84, 15, 15, W, 5) + rr(-128, -14, 256, 14, 6, '#9AA6BF'),
  escritorio: o => { const w = o.w || 520; return rr(-w / 2 + 26, -112, 26, 112, 4, '#8A4B23') + rr(w / 2 - 52, -112, 26, 112, 4, '#8A4B23') + rr(-w / 2, -140, w, 34, 10, o.color || '#C9743A'); },
  taza: () => p('M34 -56 q34 0 28 24 q-4 18 -32 14', 'none', 9) + p('M-36 -68 H36 L30 -8 Q0 4 -30 -8Z', W) + el(0, -68, 36, 9, '#6B3A1E', 6) + `<path d="M-12 -86 q-10 -14 0 -26 q10 -12 0 -26 M14 -86 q-10 -14 0 -26 q10 -12 0 -26" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".9"/>`,
  basurero: () => p('M-66 -150 H66 L52 0 H-52Z', '#C9CFDD') + p('M-26 -124 L-20 -24 M0 -124 V-24 M26 -124 L20 -24', 'none', 6) + rr(-80, -172, 160, 26, 10, '#9AA6BF') + rr(-24, -192, 48, 22, 8, '#9AA6BF'),
  cinta: () => { const h = [0, 1, 2, 3, 4].map(i => rr(-150 + i * 62, -66, 34, 18, 4, W, 0) + rr(-150 + i * 62, -20, 34, 18, 4, W, 0)).join(''); return rr(-162, -78, 324, 86, 8, INK) + h; },
  claqueta: () => rr(-90, -126, 180, 126, 10, '#3A3F5C') + `<g transform="rotate(-10 -90 -130)">${rr(-90, -166, 180, 36, 6, W)}${[0, 1, 2].map(i => `<path d="M${-70 + i * 58} -164 h26 l-16 32 h-26Z" fill="${INK}"/>`).join('')}</g>` + texto('90%', 0, -62, { size: 48, f: 'titulo', fill: '#FFD93B' }).s,
  bebe: () => sombra(80) + p('M-78 -40 Q-90 -112 -30 -118 H30 Q90 -112 78 -40 Q70 -4 0 -4 Q-70 -4 -78 -40Z', '#FF8FC2') + p('M-70 -78 Q0 -44 74 -84', 'none', 5) + el(0, -132, 54, 50, PIEL.a) + p('M-28 -130 q9 9 18 0 M10 -130 q9 9 18 0', 'none', 6) + el(0, -108, 9, 8, '#FFD93B', 5) + p('M-4 -182 q16 -20 14 4', 'none', 6),
  pcMantas: () => sombra(130) + rr(-104, -196, 208, 180, 18, '#DDE6F7') + rr(-82, -176, 164, 74, 8, INK, 0) + `<path d="M-40 -146 q12 -16 24 0 M16 -146 q12 -16 24 0 M-14 -124 q14 12 28 0" fill="none" stroke="#7CFFCB" stroke-width="7" stroke-linecap="round"/>` + p('M-128 -100 Q-60 -72 0 -92 Q70 -112 128 -90 L136 -6 Q0 14 -136 -6Z', '#FF4F5E') + p('M-126 -56 Q0 -26 130 -52', 'none', 5) + p('M-70 -84 V2 M0 -92 V4 M70 -102 V2', 'none', 5) + p('M-40 -216 l-22 -20 M0 -222 V-250 M40 -216 l22 -20', 'none', 8),
  calendario: o => rr(-100, -216, 200, 212, 18, W) + p('M-100 -160 V-198 Q-100 -216 -82 -216 H82 Q100 -216 100 -198 V-160Z', '#FF4F5E') + rr(-60, -238, 18, 42, 8, W, 6) + rr(42, -238, 18, 42, 8, W, 6) + texto(o.arriba || 'DIC', 0, -180, { size: 30, f: 'titulo', fill: W }).s + texto(o.text || '31', 0, -82, { size: o.size || 98, f: 'titulo' }).s,
  documento: o => { const w = o.w || 250, h = o.h || 320; return rr(-w / 2, -h, w, h, 14, W) + `<rect x="${-w / 2 + 4}" y="${-h + 4}" width="${w - 8}" height="54" rx="10" fill="${o.color || '#5B3DF5'}"/>` + texto(o.arriba || 'VACANTE', 0, -h + 32, { size: 30, f: 'titulo', fill: W }).s + texto(o.text || '', 0, -h / 2 + 24, { size: o.size || 40, f: 'titulo', max: w - 30 }).s; },
  pastel: o => sombra(130) + rr(-120, -20, 240, 16, 8, '#C9CFDD') + rr(-98, -108, 196, 90, 14, '#FF8FC2') + p('M-98 -82 V-94 Q-98 -112 -80 -112 H80 Q98 -112 98 -94 V-82 q-16 26 -32 0 q-16 26 -33 0 q-16 26 -33 0 q-16 26 -33 0 q-16 26 -32 0Z', W) + texto(o.text || '1,5', 0, -146, { size: o.size || 72, f: 'titulo', fill: '#FFD93B', borde: 13 }).s + `<g transform="translate(0,${-160 - (o.size || 72) * .5})">${p('M0 0 q-16 -20 0 -42 q16 22 0 42Z', '#FF8A3D', 6)}</g>`,
  fuego: () => p('M0 0 Q-76 -4 -70 -72 Q-66 -108 -38 -132 Q-42 -96 -22 -88 Q-26 -150 18 -186 Q14 -142 44 -116 Q78 -86 70 -46 Q62 -2 0 0Z', '#FF6B2D') + p('M0 -8 Q-36 -10 -34 -46 Q-30 -70 -8 -92 Q-6 -66 14 -58 Q36 -44 32 -28 Q26 -8 0 -8Z', '#FFD93B', 0),
  hielo: o => { const w = o.w || 330, h = o.h || 470; return `<g opacity=".97"><path d="M${-w / 2} -14 L${-w / 2 + 10} ${-h + 34} Q${-w / 4} ${-h - 14} 0 ${-h + 6} Q${w / 4} ${-h - 18} ${w / 2 - 8} ${-h + 40} L${w / 2} -10 Q0 16 ${-w / 2} -14Z" fill="#8FE0FF" fill-opacity=".34" ${st(8)}/><path d="M${-w / 2 + 30} ${-h + 80} V${-h + 210} M${-w / 2 + 54} ${-h + 66} V${-h + 120} M${w / 2 - 34} -150 V-60" stroke="#fff" stroke-width="12" stroke-linecap="round"/></g>` + [-1, -.35, .3, .85].map((k, i) => p(`M${k * w / 2 - 16} -6 l12 ${40 + i * 8 % 20} l14 ${-40 - i * 8 % 20}Z`, '#E6F8FF', 6)).join(''); },
  lupa: () => p('M22 -62 L64 -8', 'none', 26) + `<path d="M22 -62 L64 -8" stroke="#FFD93B" stroke-width="13" stroke-linecap="round"/>` + el(-10, -104, 50, 50, 'rgba(200,240,255,.75)', 12) + `<path d="M-36 -116 q8 -20 28 -20" stroke="#fff" stroke-width="8" fill="none" stroke-linecap="round"/>`,
  // Llave dorada (clave, contraseña, API key). Base centrada; giro opcional. text opcional en la argolla.
  llave: o => { const c = o.color || '#FFD93B'; return `<g transform="rotate(${o.giro ?? -18} 0 -70)">` + p('M-20 -86 H150 Q162 -86 162 -74 V-58 H140 V-24 H114 V-58 H94 V-36 H70 V-58 H-20Z', c, 8) + el(-74, -72, 66, 66, c, 8) + el(-74, -72, 26, 26, CREMA, 7) + `<path d="M-120 -104 q14 -26 42 -30" stroke="#fff" stroke-width="9" fill="none" stroke-linecap="round" opacity=".85"/></g>`; },
  planta: () => p('M0 -60 Q-60 -90 -56 -160 Q-6 -140 0 -60 Q-10 -150 24 -196 Q56 -130 0 -60 Q30 -110 74 -112 Q62 -64 0 -60', '#3FBF6F') + p('M-46 -66 H46 L34 0 H-34Z', '#FF8A3D'),
  zzz: () => ['0,0,54', '44,-52,72', '104,-122,96'].map(a => { const [x, y, z] = a.split(',').map(Number); return texto('Z', x, y, { size: z, f: 'comic', fill: W, borde: 12 }).s; }).join(''),
  signo: o => texto(o.text || '?', 0, -50, { size: o.size || 130, f: 'titulo', fill: o.color || '#FFD93B', borde: 16 }).s,
  confeti: o => { const w = o.w || 900, h = o.h || 500; let r = 7; const R = () => (r = (r * 16807) % 2147483647) / 2147483647; return Array.from({ length: o.n || 40 }, () => `<rect x="${(R() - .5) * w}" y="${-R() * h}" width="16" height="26" rx="4" fill="${['#FF4F5E', '#FFD93B', '#3FD6A8', '#fff', '#5B3DF5'][Math.floor(R() * 5)]}" transform="rotate(${R() * 180 | 0})" transform-origin="center" style="transform-box:fill-box"/>`).join(''); },
  codigo: o => { const ls = String(o.text || '').split('\n'), z = o.size || 28, w = Math.max(...ls.map(l => ancho(l.replace(/^!/, ''), z, 'codigo'))) + 60, h = ls.length * z * 1.5 + 66; return rr(-w / 2, -h, w, h, 18, '#241C3D') + ['#FF6B7A', '#FFD93B', '#3FE08F'].map((c, i) => `<circle cx="${-w / 2 + 30 + i * 26}" cy="${-h + 26}" r="8" fill="${c}"/>`).join('') + ls.map((l, i) => { const mal = l[0] === '!'; const y = -h + 56 + i * z * 1.5; return (mal ? `<rect x="${-w / 2 + 12}" y="${y}" width="${w - 24}" height="${z * 1.45}" rx="8" fill="#FF4F5E" opacity=".55"/>` : '') + `<text class="t" x="${-w / 2 + 30}" y="${y + z * 1.05}" font-family='${F.codigo}' font-weight="700" font-size="${z}" fill="#F4F1FF" xml:space="preserve">${esc(l.replace(/^!/, ''))}</text>`; }).join(''); },
  // Onomatopeya gigante inclinada
  golpe: o => `<g transform="rotate(${o.giro ?? -8})">${texto(o.text, 0, 0, { size: o.size || 110, f: 'comic', fill: o.color || '#FFD93B', borde: o.borde || 20 }).s}</g>`,
  // Estallido con cifra
  cifra: o => { const r = o.r || 150, n = 16; const pts = Array.from({ length: n * 2 }, (_, i) => { const a = Math.PI * i / n, q = i % 2 ? r * .82 : r * 1.06; return `${Math.cos(a) * q},${Math.sin(a) * q}`; }).join(' '); let z = o.size || r * .62; while (ancho(o.text, z, 'titulo') > r * 1.45) z -= 2; return `<g transform="rotate(${o.giro ?? -6})"><polygon points="${pts}" fill="${INK}" transform="translate(9,11)"/><polygon points="${pts}" fill="${o.color || '#FF4F5E'}" ${st(8)}/>` + texto(o.text, 0, o.abajo ? -r * .16 : 0, { size: z, f: 'titulo', fill: o.colorTexto || W, borde: 12 }).s + (o.abajo ? texto(o.abajo, 0, r * .4, { size: o.sizeAbajo || r * .2, fill: o.colorAbajo || W, max: r * 1.35, lh: 1.05 }).s : '') + '</g>'; },
  // Globo de diálogo: x,y = centro; cola = [x,y] absolutos de la punta
  globo: o => {
    const z = o.size || 38, t = texto(o.text, 0, 0, { size: z, max: o.w || 340 }), w = t.w + 64, h = t.h + 44, tipo = o.tipo || 'habla', fill = o.color || W;
    let forma, cola = '';
    const [cx, cy] = o.cola ? [(o.cola[0] - o.x), (o.cola[1] - o.y)] : [0, 0];
    if (tipo === 'grito') { const n = 18; const pts = Array.from({ length: n * 2 }, (_, i) => { const a = Math.PI * i / n + .09, q = i % 2 ? 1.06 : 1.36; return `${Math.cos(a) * w / 2 * q},${Math.sin(a) * h / 2 * q * 1.12}`; }).join(' '); forma = s => `<polygon points="${pts}" fill="${fill}" ${s ? st(7) : ''}/>`; }
    else forma = s => rr(-w / 2, -h / 2, w, h, Math.min(44, h / 2), fill, s ? 7 : 0);
    if (o.cola && tipo === 'piensa') { cola = [.62, .84].map((k, i) => el(cx * k + 0, cy * k, 15 - i * 5, 13 - i * 4, fill, 6)).join(''); return cola + forma(1) + t.s; }
    if (o.cola) { const vert = Math.abs(cy) / h > Math.abs(cx) / w; const bx = Math.max(-w / 2 + 50, Math.min(w / 2 - 50, cx * .5)), by = Math.max(-h / 2 + 34, Math.min(h / 2 - 34, cy * .5)); const d = vert ? `M${bx - 24} ${Math.sign(cy) * (h / 2 - 14)} L${cx} ${cy} L${bx + 24} ${Math.sign(cy) * (h / 2 - 14)}Z` : `M${Math.sign(cx) * (w / 2 - 14)} ${by - 22} L${cx} ${cy} L${Math.sign(cx) * (w / 2 - 14)} ${by + 22}Z`; return p(d, fill, 7) + forma(1) + p(d, fill, 0) + t.s; }
    return forma(1) + t.s;
  },
  texto: o => texto(o.text, 0, 0, { size: o.size || 36, f: o.fuente || 'cuerpo', fill: o.color || INK, max: o.w || 9999, borde: o.borde || 0, bordeColor: o.bordeColor || INK }).s,
  // Etiqueta con fondo
  cartel: o => { const z = o.size || 34, t = texto(o.text, 0, 0, { size: z, max: o.w || 420, fill: o.colorTexto || INK, f: o.fuente || 'cuerpo' }); return `<g transform="rotate(${o.giro ?? 0})">` + rr(-t.w / 2 - 24 + 7, -t.h / 2 - 14 + 8, t.w + 48, t.h + 28, 14, INK, 0) + rr(-t.w / 2 - 24, -t.h / 2 - 14, t.w + 48, t.h + 28, 14, o.color || W, 6) + t.s + '</g>'; },
  svg: o => o.svg || '',
};
const dibujar = arte => (arte || []).map(o => { const f = OBJ[o.k]; if (!f) throw new Error('Pieza desconocida: ' + o.k + '. Hay: ' + Object.keys(OBJ).join(', ')); return `<g transform="translate(${o.x || 0},${o.y || 0}) rotate(${o.rot || 0}) scale(${(o.flip ? -1 : 1) * (o.s || 1)},${o.s || 1})">${f(o)}</g>`; }).join('');

let _id = 0;
function fondo(w, h, pal, o = {}) {
  const c = PAL[pal] || PAL.amarillo, cx = o.cx ?? w / 2, cy = o.cy ?? h * .62, R = Math.hypot(w, h), n = 14, id = 'h' + (++_id), piso = o.piso === false ? 0 : (o.piso ?? h * .2);
  const rayos = Array.from({ length: n }, (_, i) => { const a = 2 * Math.PI * i / n, b = a + Math.PI / n; return `<path d="M${cx} ${cy} L${cx + R * Math.cos(a)} ${cy + R * Math.sin(a)} L${cx + R * Math.cos(b)} ${cy + R * Math.sin(b)}Z" fill="${c.rayo}"/>`; }).join('');
  return `<rect width="${w}" height="${h}" fill="${c.bg}"/>${rayos}<defs><pattern id="${id}" width="22" height="22" patternUnits="userSpaceOnUse" patternTransform="rotate(30)"><circle cx="6" cy="6" r="3.6" fill="${INK}" opacity=".09"/></pattern></defs><rect width="${w}" height="${h}" fill="url(#${id})"/>`
    + (piso ? `<rect x="-10" y="${h - piso}" width="${w + 20}" height="${piso + 10}" fill="${c.piso}" ${st(7)}/>` : '');
}
// Título: *palabra* va sobre un marcador de color. Ajusta el tamaño solo.
function titulo(t, x, y, w, maxH, pal, maxSize = 116) {
  const c = PAL[pal] || PAL.amarillo, claro = c.claro, f = 'titulo';
  const pal2 = []; let em = false;
  for (const tok of String(t).split(/(\*)/)) { if (tok === '*') { em = !em; continue; } tok.split(/\s+/).filter(Boolean).forEach(q => pal2.push({ q, em, junto: false })); }
  let size = maxSize, ls;
  // Parte en líneas; deja aire extra a los lados de la palabra resaltada
  const armar = (z, W0) => { const r = [[]], sp = ancho(' ', z, f) * 1.15; let l = 0;
    for (const q of pal2) { const a = ancho(q.q, z, f), prev = r.at(-1).at(-1), g = prev ? sp + (prev.em !== q.em ? 18 : 0) : 0; if (prev && l + g + a > W0) { r.push([]); l = 0; r.at(-1).push({ ...q, a, g: 0 }); l = a; } else { r.at(-1).push({ ...q, a, g }); l += g + a; } }
    return r; };
  for (; size > 50; size -= 3) { ls = armar(size, w - 40); if (ls.length * size * 1.1 <= maxH && Math.max(...pal2.map(q => ancho(q.q, size, f))) <= w - 40) break; }
  // Equilibra las líneas: mismo número de líneas con el menor ancho posible
  for (let W1 = w - 40; W1 > 200; W1 -= 12) { const r = armar(size, W1); if (r.length > ls.length || pal2.some(q => ancho(q.q, size, f) > W1)) break; ls = r; }
  const sp = ancho(' ', size, f) * 1.15, lh = size * 1.1; let s = '', s2 = '';
  ls.forEach((ln, i) => { const tw = ln.reduce((a, q) => a + q.a + q.g, 0); let cx = x + (w - tw) / 2; const by = y + lh * i + size * .9;
    for (let j = 0; j < ln.length; j++) { const q = ln[j]; cx += q.g;
      if (q.em && !(j && ln[j - 1].em)) { let k = j, ew = 0; while (k < ln.length && ln[k].em) { ew += ln[k].a + (k > j ? sp : 0); k++; } s += `<g transform="rotate(-1.5 ${cx + ew / 2} ${by})">${rr(cx - 16 + 7, by - size * .82 + 8, ew + 32, size * .98, 16, INK, 0)}${rr(cx - 16, by - size * .82, ew + 32, size * .98, 16, c.marca, 7)}</g>`; }
      s2 += `<text class="t" x="${cx}" y="${by}" font-family='${F[f]}' font-size="${size}" fill="${q.em ? c.marcaTxt : claro ? '#fff' : INK}">${esc(q.q)}</text>`; cx += q.a; } });
  return { s: s + s2, h: ls.length * lh };
}
function pie(spec, y) {
  const mini = `<g transform="translate(74,${y + 100}) scale(.235)">${persona({ busto: true, animo: 'feliz', lentes: true, ropa: '#FFD93B' })}</g>`;
  return `<rect x="0" y="${y}" width="1080" height="${1350 - y}" fill="${INK}"/><defs><clipPath id="av"><circle cx="74" cy="${y + 40}" r="33"/></clipPath></defs><circle cx="74" cy="${y + 40}" r="36" fill="#fff"/><circle cx="74" cy="${y + 40}" r="33" fill="#5B3DF5"/><g clip-path="url(#av)"><g transform="translate(0,14)">${mini}</g></g>`
    + `<text class="t" x="126" y="${y + 37}" font-family="'Lilita One'" font-size="33" fill="#fff">Luis Molina</text><text class="t" x="126" y="${y + 64}" font-family="Nunito" font-weight="800" font-size="22" fill="#C9C2E6">IA y .NET sin aburrirte</text>`
    + `<text class="t" x="1040" y="${y + 50}" text-anchor="end" font-family="Nunito" font-weight="800" font-size="24" fill="#FFD93B">${esc(spec.pie || 'linkedin.com/in/luismolinadev97')}</text>`;
}
const etiqueta = (t, x, y) => t ? OBJ_G({ k: 'cartel', text: t.toUpperCase(), x, y, size: 27, fuente: 'titulo', giro: -3, color: '#fff' }) : '';
const OBJ_G = o => dibujar([o]);
const marco = (x, y, w, h, inner, r = 20) => { const id = 'c' + (++_id); return `<defs><clipPath id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}"/></clipPath></defs><g clip-path="url(#${id})"><g transform="translate(${x},${y})">${inner}</g></g><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="none" ${st(9)}/>`; };
function componer(spec) {
  const c = spec.color || 'amarillo', PY = 1268, top = spec.etiqueta ? 104 : 44; let s = '';
  if (spec.layout === 'comic') {
    const n = spec.vinetas.length, T = titulo(spec.titulo, 40, top, 1000, 230, c, 100);
    s = fondo(1080, 1350, c, { piso: false, cy: 200 }) + T.s;
    const y0 = top + T.h + 26, g = 22, cols = n === 3 ? 1 : 2, filas = Math.ceil(n / cols), w = (1080 - 72 - g * (cols - 1)) / cols, h = (PY - 26 - y0 - g * (filas - 1)) / filas;
    spec.vinetas.forEach((v, i) => { const x = 36 + (i % cols) * (w + g), y = y0 + Math.floor(i / cols) * (h + g);
      const t = texto(v.texto || '', w / 2, 0, { size: v.size || 31, max: w - 48, lh: 1.12 }), ch = v.texto ? t.h + 26 : 0;
      // El arte se dibuja en un lienzo de 490 x 400 que se ajusta al hueco libre
      const libre = h - ch, k = Math.min(w / 490, libre / 400);
      const tx = texto(v.texto || '', w / 2, ch / 2, { size: v.size || 31, max: w - 48, lh: 1.12 });
      s += marco(x, y, w, h, fondo(w, h, v.color || ['celeste', 'coral', 'lila', 'menta'][i % 4], { cy: ch + libre * .55, piso: Math.max(40, 74 * k) }) + `<g transform="translate(${w / 2 - 245 * k},${h - 400 * k}) scale(${k})">${dibujar(v.arte)}</g>` + (ch ? `<rect x="-5" y="-5" width="${w + 10}" height="${ch + 5}" fill="#fff" ${st(7)}/>` + tx.s : '')); });
  } else if (spec.layout === 'vs') {
    const T = titulo(spec.titulo, 40, top, 1000, 240, c, 104); s = fondo(1080, 1350, c, { piso: false, cy: 200 }) + T.s;
    const y0 = top + T.h + 28, h = PY - 26 - y0, w = 493;
    spec.lados.slice(0, 2).forEach((v, i) => { const x = i ? 1080 - 36 - w : 36, k = 1; const t = texto(v.texto || '', w / 2, 52, { size: v.size || 44, f: 'titulo', max: w - 40, fill: INK });
      const hh = t.h + 40, tx = texto(v.texto || '', w / 2, hh / 2, { size: v.size || 44, f: 'titulo', max: w - 40 });
      // Lienzo del lado: 493 de ancho; y=0 es el piso (usa y negativas hacia arriba)
      s += marco(x, y0, w, h, fondo(w, h, v.color || ['celeste', 'coral'][i], { piso: 120 }) + `<g transform="translate(0,${h - 50})">${dibujar(v.arte)}</g><rect x="-5" y="-5" width="${w + 10}" height="${hh + 5}" fill="#fff" ${st(7)}/>` + tx.s); });
    if (spec.vs !== false) s += OBJ_G({ k: 'cifra', x: 540, y: y0 + h * (spec.vsY || .4), r: 78, text: spec.vs || 'VS', size: 62, color: '#FF4F5E' });
  } else { // escena
    const T = titulo(spec.titulo, 40, top, 1000, spec.altoTitulo || 330, c, 122);
    // Lienzo de la escena: 1080 de ancho; y=0 es el piso (usa y negativas hacia arriba)
    s = fondo(1080, PY, c, { piso: spec.piso ?? 190, cy: 780 }) + `<g transform="translate(0,${PY - 60})">${dibujar(spec.arte)}</g>` + T.s;
    window.__libre = PY - 60 - top - T.h;
  }
  s += (spec.etiqueta ? etiqueta(spec.etiqueta, 540, 58) : '') + pie(spec, PY);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" viewBox="0 0 1080 1350">${s}</svg>`;
}
