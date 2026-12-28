// Plantilla ILUSTRADA (cómic) para posts de LinkedIn: 1080x1350 PNG a partir de un JSON.
// Uso: node templates/ilustrado.js spec.json salida.png
// Ejemplos con su imagen: templates/ilustra/ejemplos/
//
// COMUNES: "titulo" (*palabra* = resaltada; ideal 4 a 8 palabras), "etiqueta" (cartelito superior, 1 a 3 palabras),
//          "color": amarillo | coral | menta | lila | celeste | rosa | noche
// LAYOUTS
// - escena  una sola ilustración grande: "arte": [...]. Lienzo 1080 de ancho; y=0 es el piso, hacia arriba es negativo.
//           La consola imprime cuánto alto queda libre bajo el título ("piso" y "altoTitulo" opcionales).
// - comic   3 o 4 viñetas: "vinetas": [{"texto","color","arte":[...]}]. Lienzo de cada viñeta 490x400, y=0 ARRIBA; apoya en y≈380.
// - vs      dos lados: "lados": [{"texto","color","arte"},{...}]. Lienzo 493 de ancho; y=0 es el piso, hacia arriba negativo.
//           "vs": texto del estallido central (false lo quita), "vsY": 0 a 1 altura.
// ARTE: lista de piezas en orden de atrás hacia adelante. Todas: k, x, y (base centrada), s (escala), flip, rot.
// - persona      (≈480 de alto) animo: feliz panico confundido cansado enojado sospecha triste nervioso dormido
//                brazos | izq | der: abajo arriba cabeza senala cadera barbilla frente saluda encoge
//                pelo: corto copete rizos largo mono gorro; colorPelo; piel: a b c d; ropa: color; lentes, barba, audifonos, busto (sin piernas)
// - robot        (la IA, ≈400) animo: feliz seguro duda error; brazos|izq|der: abajo arriba pulgar ofrece
// - servidor     (≈410) y reproductor (≈375): mismos ánimos que persona
// - monitor, laptop (con "text" opcional), laptopAtras, escritorio (w), taza, basurero, cinta, claqueta, bebe, pcMantas,
//   calendario (arriba, text), documento (arriba, text, w, h), pastel (text), fuego, hielo (w, h), lupa, planta, zzz, signo (text), confeti (w, h, n)
// - codigo       text con \n; una línea que empieza con ! sale marcada en rojo
// - globo        x,y = CENTRO; text, w (ancho máx. del texto), size, cola: [x,y] de la punta; tipo: habla piensa grito
// - golpe        onomatopeya gigante (text, size, color, giro); cifra: estallido con número (text, abajo, r, color)
// - cartel       etiqueta con fondo (text, color, colorTexto, w, giro); texto: texto suelto
// - svg          dibujo propio: "svg": "<path .../>" (contorno #1B1526 de 7 px, colores planos) para lo que no exista
// Para una pieza nueva reutilizable, agrégala en OBJ dentro de templates/ilustra/lib.js.
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const [, , inF, outF] = process.argv;
if (!inF || !outF) { console.error('Uso: node templates/ilustrado.js spec.json salida.png'); process.exit(1); }
const spec = JSON.parse(fs.readFileSync(inF, 'utf8'));
const dir = path.join(__dirname, 'ilustra');
const font = (fam, file, w) => `@font-face{font-family:"${fam}";font-weight:${w};src:url(data:font/woff2;base64,${fs.readFileSync(path.join(dir, 'fuentes', file)).toString('base64')}) format("woff2")}`;
const css = font('Lilita One', 'lilita-one-latin-400-normal.woff2', 400) + font('Nunito', 'nunito-latin-800-normal.woff2', 800) + font('Nunito', 'nunito-latin-900-normal.woff2', 900) + font('Bangers', 'bangers-latin-400-normal.woff2', 400);
(async () => {
  const b = await chromium.launch();
  try {
    const pg = await b.newPage({ viewport: { width: 1080, height: 1350 } });
    await pg.setContent(`<!doctype html><meta charset="utf-8"><style>${css}*{margin:0}body{width:1080px;height:1350px;overflow:hidden}svg{display:block}</style><body></body>`);
    await pg.evaluate(() => Promise.all(['400 40px "Lilita One"', '800 40px Nunito', '900 40px Nunito', '400 40px Bangers'].map(f => document.fonts.load(f, 'aáñ¿'))));
    await pg.addScriptTag({ path: path.join(dir, 'lib.js') });
    const r = await pg.evaluate(sp => {
      document.body.innerHTML = componer(sp);
      const fuera = [];
      document.querySelectorAll('text.t').forEach(t => {
        const q = t.getBoundingClientRect(), c = t.closest('[clip-path]'); let L = 0, T = 0, R = 1080, B = 1350;
        if (c && c.getAttribute('clip-path') !== 'url(#av)') { const k = document.querySelector(c.getAttribute('clip-path').slice(4, -1) + ' rect'); if (k) { L = +k.getAttribute('x'); T = +k.getAttribute('y'); R = L + +k.getAttribute('width'); B = T + +k.getAttribute('height'); } }
        if (q.left < L - 1 || q.right > R + 1 || q.top < T - 8 || q.bottom > B + 8) fuera.push(t.textContent);
      });
      return { fuera, libre: window.__libre };
    }, spec);
    fs.mkdirSync(path.dirname(path.resolve(outF)), { recursive: true });
    await pg.screenshot({ path: outF });
    if (r.libre) console.log(`Alto libre bajo el título: ${Math.round(r.libre)} px`);
    if (r.fuera.length) console.log('AVISO, texto cortado: ' + r.fuera.join(' | '));
    console.log('OK ' + outF);
  } finally { await b.close(); }
})().catch(e => { console.error(e.message); process.exit(1); });
