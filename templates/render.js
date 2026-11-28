// Genera la imagen de un post de LinkedIn (1080x1350 PNG) a partir de un JSON.
// Uso: node templates/render.js spec.json salida.png
//
// spec.json:
// {
//   "variant": "edu" | "ia" | "tip" | "story" | "trend" | "debate",
//   "tag": "Fundamentos",            // etiqueta superior
//   "number": "01",                  // opcional: número del post educativo
//   "title": "¿Qué es *programar*?", // *texto* = palabra resaltada
//   "lead": "Frase corta de apoyo.",
//   "bullets": ["**algoritmo** es la receta", "..."],  // máx. 3, **texto** = negrita
//   "code": "linea 1\nlinea 2",      // opcional, máx. 5 líneas (edu / tip)
//   "prompt": "Actúa como...",       // opcional, solo variant "ia": prompt para copiar
//   "promptLabel": "Copia este prompt"
// }
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const [, , specPath, outPath] = process.argv;
if (!specPath || !outPath) {
  console.error('Uso: node templates/render.js spec.json salida.png');
  process.exit(1);
}
const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));

const esc = (s = '') => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const inline = (s = '') => esc(s)
  .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
  .replace(/\*(.+?)\*/g, '<em>$1</em>');

// Paleta por variante: a/b/c = degradado de la palabra resaltada; icons = color de cada viñeta;
// orb1/orb2 = luces de fondo.
const THEMES = {
  debate: { label: 'Conversemos',   a: '#67E8F9', b: '#22D3EE', c: '#5EEAD4', dot: '#22D3EE', orb1: '#06B6D4', orb2: '#4F46E5', icons: ['#34D399', '#A5B4FC', '#22D3EE'] },
  edu:    { label: 'Aprende',       a: '#93C5FD', b: '#60A5FA', c: '#67E8F9', dot: '#60A5FA', orb1: '#3B82F6', orb2: '#4F46E5', icons: ['#60A5FA', '#A5B4FC', '#22D3EE'] },
  tip:    { label: 'Tip',           a: '#6EE7B7', b: '#34D399', c: '#5EEAD4', dot: '#34D399', orb1: '#10B981', orb2: '#0891B2', icons: ['#34D399', '#5EEAD4', '#A5B4FC'] },
  ia:     { label: 'IA para todos', a: '#D8B4FE', b: '#C084FC', c: '#A5B4FC', dot: '#C084FC', orb1: '#8B5CF6', orb2: '#4F46E5', icons: ['#C084FC', '#A5B4FC', '#22D3EE'] },
  story:  { label: 'Historia real', a: '#FDE68A', b: '#FBBF24', c: '#FDBA74', dot: '#FBBF24', orb1: '#F59E0B', orb2: '#4F46E5', icons: ['#FBBF24', '#FDBA74', '#A5B4FC'] },
  trend:  { label: 'Tendencia',     a: '#FDA4AF', b: '#FB7185', c: '#F0ABFC', dot: '#FB7185', orb1: '#F43F5E', orb2: '#7C3AED', icons: ['#FB7185', '#F0ABFC', '#A5B4FC'] },
};
const t = THEMES[spec.variant] || THEMES.edu;
const rgba = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };

const arrow = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M13.5 4.5L21 12m0 0l-7.5 7.5M21 12H3" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const bullets = (spec.bullets || []).slice(0, 3).map((b, i) => {
  const c = t.icons[i % 3];
  return `<article><div class="ico" style="color:${c};background:${rgba(c, .1)};border-color:${rgba(c, .3)}">${arrow}</div><div class="btxt">${inline(b)}</div></article>`;
}).join('');
const code = spec.code ? `<pre>${esc(spec.code.split('\n').slice(0, 5).join('\n'))}</pre>` : '';
const prompt = spec.prompt
  ? `<div class="prompt"><div class="plabel"><span class="pdot"></span>${esc(spec.promptLabel || 'Copia este prompt')}</div><p>${esc(spec.prompt)}</p></div>`
  : '';
const tagText = spec.tag || t.label;
const badgeParts = [];
if (spec.number) badgeParts.push('#' + spec.number);
badgeParts.push(tagText);
if (!spec.number && tagText.toLowerCase() !== t.label.toLowerCase()) badgeParts.unshift(t.label);
const badge = badgeParts.map(esc).join(' · ');
const titleLen = (spec.title || '').replace(/\*/g, '').length;
const titleSize = titleLen > 60 ? 64 : titleLen > 38 ? 74 : 86;
const verified = '<svg class="ver" viewBox="0 0 20 20"><path fill-rule="evenodd" clip-rule="evenodd" d="M6.267 3.455a3.066 3.066 0 001.745-.723 3.066 3.066 0 013.976 0 3.066 3.066 0 001.745.723 3.066 3.066 0 012.812 2.812c.051.643.304 1.254.723 1.745a3.066 3.066 0 010 3.976 3.066 3.066 0 00-.723 1.745 3.066 3.066 0 01-2.812 2.812 3.066 3.066 0 00-1.745.723 3.066 3.066 0 01-3.976 0 3.066 3.066 0 00-1.745-.723 3.066 3.066 0 01-2.812-2.812 3.066 3.066 0 00-.723-1.745 3.066 3.066 0 010-3.976 3.066 3.066 0 00.723-1.745 3.066 3.066 0 012.812-2.812zm7.44 5.252a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"/></svg>';
const liIcon = '<span class="li"><svg viewBox="0 0 24 24"><path fill="#fff" d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.46 8.76c.98 0 1.77-.79 1.77-1.77A1.77 1.77 0 0 0 6.46 5.22a1.77 1.77 0 0 0-1.77 1.77c0 .98.79 1.77 1.77 1.77m1.4 9.74v-8.37H5.06v8.37h2.8z"/></svg></span>';

const html = `<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1350px;background:#070B14;color:#F1F5F9;font-family:"Plus Jakarta Sans",Inter,"Segoe UI",Arial,sans-serif;display:flex;flex-direction:column;padding:80px 76px 64px;position:relative;overflow:hidden;-webkit-font-smoothing:antialiased}
.bg{position:absolute;inset:0;pointer-events:none;overflow:hidden}
.grid{position:absolute;inset:0;opacity:.75;background-size:74px 74px;background-image:linear-gradient(to right,rgba(255,255,255,.035) 2px,transparent 2px),linear-gradient(to bottom,rgba(255,255,255,.035) 2px,transparent 2px)}
.orb{position:absolute;border-radius:50%}
.o1{top:-160px;right:-160px;width:660px;height:660px;background:${rgba(t.orb1, .2)};filter:blur(180px)}
.o2{top:33%;left:-230px;width:600px;height:600px;background:${rgba(t.orb2, .25)};filter:blur(200px)}
.o3{bottom:-130px;right:80px;width:530px;height:530px;background:${rgba(t.orb1, .15)};filter:blur(190px)}
.edge{position:absolute;top:0;left:0;right:0;height:2px;background:linear-gradient(to right,transparent,${rgba(t.b, .5)},transparent)}
header,section,footer{position:relative;z-index:1}
.badge{display:inline-flex;align-items:center;gap:16px;padding:14px 28px;border-radius:999px;background:${rgba(t.orb1, .12)};border:2px solid ${rgba(t.b, .4)};color:${t.a};box-shadow:0 0 40px ${rgba(t.orb1, .3)},inset 0 0 20px ${rgba(t.orb1, .2)};font-size:23px;font-weight:800;text-transform:uppercase;letter-spacing:.16em;line-height:1}
.badge i{width:12px;height:12px;border-radius:50%;background:${t.dot};box-shadow:0 0 12px ${t.dot}}
h1{font-size:${titleSize}px;font-weight:800;letter-spacing:-.025em;line-height:1.12;color:#fff;margin-top:40px}
h1 em{font-style:normal;font-weight:800;background:linear-gradient(to right,${t.a},${t.b},${t.c});-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 0 24px ${rgba(t.b, .5)})}
.lead{font-size:33px;line-height:1.6;color:rgba(203,213,225,.9);margin-top:26px}
.lead b{color:#fff;font-weight:600}
section{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:24px;padding:36px 0}
article{display:flex;align-items:center;gap:28px;padding:30px 32px;border-radius:24px;background:rgba(15,23,42,.6);border:2px solid rgba(51,65,85,.6);box-shadow:0 20px 60px -20px rgba(0,0,0,.5)}
.ico{flex:0 0 auto;width:64px;height:64px;border-radius:16px;border:2px solid;display:flex;align-items:center;justify-content:center}
.ico svg{width:32px;height:32px}
.btxt{font-size:31px;line-height:1.35;color:#CBD5E1}
.btxt b{color:#fff;font-weight:700;letter-spacing:.01em}
.btxt em{font-style:normal;color:${t.a};font-weight:600}
pre{background:rgba(2,6,23,.7);border:2px solid rgba(51,65,85,.7);border-radius:24px;padding:30px 34px;font:27px/1.55 "JetBrains Mono",monospace;color:#E2E8F0;white-space:pre-wrap;box-shadow:0 20px 60px -20px rgba(0,0,0,.5)}
.prompt{background:rgba(15,23,42,.65);border:2px solid ${rgba(t.b, .45)};border-radius:24px;padding:30px 34px;box-shadow:0 0 70px -16px ${rgba(t.orb1, .35)}}
.plabel{display:flex;align-items:center;gap:12px;font:600 21px "JetBrains Mono",monospace;color:${t.a};text-transform:uppercase;letter-spacing:.1em;margin-bottom:16px}
.pdot{width:10px;height:10px;border-radius:50%;background:${t.dot}}
.prompt p{font-size:28px;line-height:1.5;color:#F1F5F9}
footer{padding-top:32px;border-top:2px solid rgba(30,41,59,.9);display:flex;justify-content:space-between;align-items:flex-end;gap:24px}
.name{display:flex;align-items:center;gap:12px;font-size:36px;font-weight:700;letter-spacing:-.01em;color:#fff}
.ver{width:32px;height:32px;fill:${t.b}}
.role{white-space:nowrap;font-size:25px;font-weight:500;color:#94A3B8;margin-top:4px}
.handle{white-space:nowrap;display:flex;align-items:center;gap:12px;font:500 22px "JetBrains Mono",monospace;color:#94A3B8}
.li{width:32px;height:32px;border-radius:7px;background:#0A66C2;display:flex;align-items:center;justify-content:center}
.li svg{width:20px;height:20px}
</style></head><body>
<div class="bg"><div class="grid"></div><div class="orb o1"></div><div class="orb o2"></div><div class="orb o3"></div><div class="edge"></div></div>
<header>
<div class="badge"><i></i>${badge}</div>
<h1>${inline(spec.title || '')}</h1>
${spec.lead ? `<p class="lead">${inline(spec.lead)}</p>` : ''}
</header>
<section>${bullets}${code}${prompt}</section>
<footer>
<div><div class="name">Luis Molina ${verified}</div><div class="role">AI &amp; Automation Engineer · .NET · IA</div></div>
<div class="handle">${liIcon}linkedin.com/in/luismolinadev97</div>
</footer>
</body></html>`;

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1350 } });
  await page.setContent(html, { waitUntil: 'networkidle', timeout: 20000 }).catch(() => page.setContent(html));
  await page.waitForTimeout(500);
  // Si el contenido no entra, reduce la tipografía hasta que quepa.
  for (let i = 0; i < 6; i++) {
    const overflow = await page.evaluate(() => document.querySelector('section').scrollHeight > document.querySelector('section').clientHeight + 2);
    if (!overflow) break;
    await page.evaluate(() => {
      document.querySelectorAll('h1,.lead,.btxt,pre,.prompt p,.plabel').forEach(el => {
        const fs = parseFloat(getComputedStyle(el).fontSize);
        el.style.fontSize = (fs * 0.9) + 'px';
      });
    });
  }
  fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
  await page.screenshot({ path: outPath });
  await browser.close();
  console.log('OK ' + outPath);
})();
