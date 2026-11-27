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

const THEMES = {
  edu:   { accent: '#5B8CFF', chip: '#2F6BFF', glow: '#2F6BFF55', label: 'Aprende' },
  tip:   { accent: '#3DDC97', chip: '#13A86B', glow: '#13A86B55', label: 'Tip' },
  ia:    { accent: '#B794FF', chip: '#7C4DFF', glow: '#7C4DFF55', label: 'IA para todos' },
  story: { accent: '#FFB454', chip: '#E08A12', glow: '#E08A1255', label: 'Historia real' },
  trend: { accent: '#FF6B8B', chip: '#E0335A', glow: '#E0335A55', label: 'Tendencia' },
  debate: { accent: '#4FD1E8', chip: '#0E9DB8', glow: '#0E9DB855', label: 'Conversemos' },
};
const t = THEMES[spec.variant] || THEMES.edu;

const bullets = (spec.bullets || []).slice(0, 3).map(b => `<li>${inline(b)}</li>`).join('');
const code = spec.code ? `<pre>${esc(spec.code.split('\n').slice(0, 5).join('\n'))}</pre>` : '';
const prompt = spec.prompt
  ? `<div class="prompt"><div class="plabel">${esc(spec.promptLabel || 'Copia este prompt')}</div><p>${esc(spec.prompt)}</p></div>`
  : '';
const tagText = spec.tag || t.label;
const chip = spec.number ? `<b>#${esc(spec.number)}</b>` : `<b>${esc(t.label)}</b>`;
const tagLine = (!spec.number && tagText.toLowerCase() === t.label.toLowerCase()) ? chip : `${chip} ${esc(tagText)}`;

const html = `<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1350px;background:#0E1422;color:#E8ECF4;font-family:Inter,"Segoe UI",Arial,sans-serif;display:flex;flex-direction:column;padding:84px 80px 64px;position:relative;overflow:hidden}
body:before{content:"";position:absolute;right:-220px;top:-220px;width:620px;height:620px;border-radius:50%;background:radial-gradient(circle,${t.glow},transparent 70%)}
main{flex:1;display:flex;flex-direction:column;justify-content:center;position:relative}
.tag{display:inline-flex;gap:12px;align-items:center;font:600 26px "JetBrains Mono",monospace;color:${t.accent};letter-spacing:.04em;text-transform:uppercase}
.tag b{background:${t.chip};color:#fff;border-radius:10px;padding:6px 14px}
h1{font-size:${(spec.title || '').length > 38 ? 72 : 92}px;line-height:1.05;font-weight:800;margin:40px 0 28px;letter-spacing:-.02em}
h1 em{font-style:normal;color:${t.accent}}
.lead{font-size:34px;line-height:1.4;color:#B7C0D3;max-width:900px}
ul{list-style:none;margin:44px 0 0;display:grid;gap:22px}
li{font-size:32px;line-height:1.35;padding-left:46px;position:relative}
li:before{content:"→";position:absolute;left:0;color:${t.accent};font-weight:800}
li em{font-style:normal;color:${t.accent}}
pre{margin-top:44px;background:#0A0F1A;border:2px solid #1E2A44;border-radius:18px;padding:30px 34px;font:28px/1.55 "JetBrains Mono",monospace;color:#D6DEEE;white-space:pre-wrap}
.prompt{margin-top:44px;background:#0A0F1A;border:2px solid ${t.chip};border-radius:18px;padding:30px 34px}
.plabel{font:600 22px "JetBrains Mono",monospace;color:${t.accent};text-transform:uppercase;letter-spacing:.06em;margin-bottom:14px}
.prompt p{font-size:29px;line-height:1.45;color:#E8ECF4}
footer{display:flex;justify-content:space-between;align-items:center;border-top:2px solid #1E2A44;padding-top:30px;font-size:26px;color:#8D97AD;position:relative}
footer strong{color:#E8ECF4;font-size:30px}
</style></head><body>
<main>
<div class="tag">${tagLine}</div>
<h1>${inline(spec.title || '')}</h1>
${spec.lead ? `<p class="lead">${inline(spec.lead)}</p>` : ''}
${bullets ? `<ul>${bullets}</ul>` : ''}
${code}${prompt}
</main>
<footer><div><strong>Luis Molina</strong><br>AI &amp; Automation Engineer · .NET · IA</div><div>linkedin.com/in/luismolinadev97</div></footer>
</body></html>`;

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1350 } });
  await page.setContent(html, { waitUntil: 'networkidle', timeout: 20000 }).catch(() => page.setContent(html));
  await page.waitForTimeout(500);
  // Si el contenido no entra, reduce la tipografía hasta que quepa.
  for (let i = 0; i < 6; i++) {
    const overflow = await page.evaluate(() => document.body.scrollHeight > 1350);
    if (!overflow) break;
    await page.evaluate(() => {
      document.querySelectorAll('h1,.lead,li,pre,.prompt p').forEach(el => {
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
