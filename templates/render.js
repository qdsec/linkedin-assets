// Genera la imagen de un post de LinkedIn (1080x1350 PNG) a partir de un JSON.
// Uso: node templates/render.js spec.json salida.png
//
// Campos comunes:
// {
//   "variant": "edu" | "ia" | "tip" | "story" | "trend" | "debate",   // paleta y etiqueta
//   "layout": "cards" | "flow" | "compare" | "timeline" | "code" | "stat" | "chat" | "mermaid",
//   "tag": "Fundamentos",            // etiqueta superior
//   "number": "01",                  // opcional: número del post educativo
//   "title": "¿Qué es *programar*?", // *texto* = palabra resaltada
//   "lead": "Frase corta de apoyo."  // opcional (en layouts con mucho contenido, mejor omitirla)
// }
// En todos los textos: **texto** = negrita, *texto* = color de acento.
//
// LAYOUTS (el cuerpo de la imagen). Si no se indica, "cards".
// - cards    (por defecto): "bullets": ["...", "..."] máx. 3; opcional "code" (máx. 5 líneas)
//            y, en variant "ia", "prompt" + "promptLabel".
// - flow     pasos conectados con flechas (procesos, peticiones HTTP, pipelines):
//            "steps": [{"t": "Cliente", "d": "Envía GET /api/pedidos"}, ...]  2 a 5 pasos ("d" opcional)
// - compare  columnas lado a lado (A vs B, antes/después, posturas de un debate):
//            "columns": [{"title": "Monolito", "tone": "bad|good|a|b|c", "items": ["...", "..."]}, ...]
//            2 o 3 columnas, máx. 4 items cada una; "vs": true muestra un círculo VS entre 2 columnas.
// - timeline línea de tiempo (incidentes, historias reales):
//            "events": [{"time": "09:30", "text": "Se ejecuta el comando"}, ...]  3 a 5 eventos;
//            "alert": true en un evento lo marca en rojo.
// - code     código malo vs bueno: "before": {"label": "Lento", "code": "..."},
//            "after": {"label": "Rápido", "code": "..."}  (máx. 5 líneas cada uno);
//            opcional "note": "Por qué funciona…".
// - stat     cifra grande protagonista (tendencias, datos): "stat": {"value": "238M", "label": "descargas al mes"},
//            opcional "bullets" (máx. 2).
// - chat     conversación con la IA (IA para todos): "chat": [{"from": "user", "text": "..."},
//            {"from": "ai", "text": "..."}]  2 a 4 mensajes.
// - mermaid  cualquier diagrama Mermaid (flujo, secuencia, clases, casos de uso, estados, ER…):
//            "mermaid": "flowchart LR\n  A[Cliente] --> B[API]"  Se dibuja con los colores de la variante.
//            Mantén 3 a 6 nodos con etiquetas cortas (2 a 4 palabras) en español para que se lea en el celular.
//            Ideal: sequenceDiagram, classDiagram, stateDiagram, erDiagram o flowchart LR corto. Evita flowchart TD largo.
//
// Ejemplos de cada layout: templates/examples/*.json (con su .png).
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


const layout = spec.layout || 'cards';
const TONES = { bad: '#FB7185', good: '#34D399', a: t.icons[0], b: t.icons[1], c: t.icons[2] };
const toneOf = (k, i) => TONES[k] || t.icons[i % 3];
let body = '';
if (layout === 'flow') {
  const steps = (spec.steps || []).slice(0, 5);
  body = `<div class="flow">${steps.map((st, i) => {
    const c = t.icons[i % 3];
    const o = typeof st === 'string' ? { t: st } : st;
    return `${i ? `<div class="fl-arrow" style="color:${rgba(t.b, .7)}">${arrow}</div>` : ''}<div class="fl-step"><div class="fl-n" style="color:${c};background:${rgba(c, .12)};border-color:${rgba(c, .45)}">${i + 1}</div><div><div class="fl-t">${inline(o.t || '')}</div>${o.d ? `<div class="fl-d">${inline(o.d)}</div>` : ''}</div></div>`;
  }).join('')}</div>`;
} else if (layout === 'compare') {
  const cols = (spec.columns || []).slice(0, 3);
  body = `<div class="cmp cmp${cols.length}">${cols.map((c, i) => {
    const col = toneOf(c.tone, i);
    const mark = c.tone === 'bad' ? '✕' : c.tone === 'good' ? '✓' : '•';
    return `${i && spec.vs && cols.length === 2 ? `<div class="vs" style="border-color:${rgba(t.b, .6)};color:${t.a}">VS</div>` : ''}<div class="cmp-col" style="border-color:${rgba(col, .45)};background:linear-gradient(180deg,${rgba(col, .12)},rgba(15,23,42,.65) 40%)"><div class="cmp-h" style="color:${col}">${inline(c.title || '')}</div><ul>${(c.items || []).slice(0, 4).map(it => `<li><span style="color:${col}">${mark}</span><span>${inline(it)}</span></li>`).join('')}</ul></div>`;
  }).join('')}</div>`;
} else if (layout === 'timeline') {
  const ev = (spec.events || []).slice(0, 5);
  body = `<div class="tl">${ev.map((e, i) => {
    const c = e.alert ? '#FB7185' : t.icons[i % 3];
    return `<div class="tl-row"><div class="tl-time" style="color:${c}">${esc(e.time || '')}</div><div class="tl-dot" style="background:${c};box-shadow:0 0 18px ${c}"></div><div class="tl-text${e.alert ? ' tl-alert' : ''}">${inline(e.text || '')}</div></div>`;
  }).join('')}</div>`;
} else if (layout === 'code') {
  const blk = (o, good) => o ? `<div class="cd ${good ? 'cd-good' : 'cd-bad'}"><div class="cd-l">${good ? '✓' : '✕'} ${esc(o.label || (good ? 'Mejor' : 'Evita'))}</div><pre>${esc(String(o.code || '').split('\n').slice(0, 5).join('\n'))}</pre></div>` : '';
  body = blk(spec.before, false) + blk(spec.after, true) + (spec.note ? `<p class="note">${inline(spec.note)}</p>` : '');
} else if (layout === 'stat') {
  const st = spec.stat || {};
  body = `<div class="stat"><div class="stat-v">${esc(st.value || '')}</div><div class="stat-l">${inline(st.label || '')}</div></div>` +
    (spec.bullets || []).slice(0, 2).map((b, i) => { const c = t.icons[i % 3]; return `<article><div class="ico" style="color:${c};background:${rgba(c, .1)};border-color:${rgba(c, .3)}">${arrow}</div><div class="btxt">${inline(b)}</div></article>`; }).join('');
} else if (layout === 'chat') {
  body = `<div class="chat">${(spec.chat || []).slice(0, 4).map(m => {
    const user = (m.from || 'user') === 'user';
    return `<div class="msg ${user ? 'msg-u' : 'msg-ai'}"><div class="who">${user ? 'Tú' : 'IA'}</div><div class="bub">${inline(m.text || '')}</div></div>`;
  }).join('')}</div>`;
} else if (layout === 'mermaid') {
  body = `<div class="mmd">${renderMermaid(spec.mermaid || '')}</div>`;
} else {
  body = `${bullets}${code}${prompt}`;
}

function renderMermaid(src) {
  const os = require('os');
  const { execFileSync } = require('child_process');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mmd-'));
  const inF = path.join(dir, 'd.mmd'), outF = path.join(dir, 'd.svg'), cfgF = path.join(dir, 'c.json');
  fs.writeFileSync(inF, src);
  fs.writeFileSync(cfgF, JSON.stringify({
    theme: 'base',
    themeVariables: {
      darkMode: true, background: 'transparent', fontFamily: 'Inter, Arial, sans-serif', fontSize: '30px',
      primaryColor: '#111A2E', primaryBorderColor: t.b, primaryTextColor: '#F1F5F9',
      secondaryColor: '#1E1B4B', secondaryBorderColor: t.icons[1], secondaryTextColor: '#F1F5F9',
      tertiaryColor: '#0F172A', tertiaryBorderColor: t.icons[2], tertiaryTextColor: '#F1F5F9',
      lineColor: rgba(t.b, .85), textColor: '#E2E8F0', mainBkg: '#111A2E', nodeBorder: t.b,
      clusterBkg: 'rgba(15,23,42,.55)', clusterBorder: 'rgba(100,116,139,.6)', edgeLabelBackground: '#0B1222',
      actorBkg: '#111A2E', actorBorder: t.b, actorTextColor: '#F1F5F9', actorLineColor: 'rgba(148,163,184,.6)',
      signalColor: '#E2E8F0', signalTextColor: '#E2E8F0', labelBoxBkgColor: '#111A2E', labelBoxBorderColor: t.b,
      labelTextColor: '#F1F5F9', loopTextColor: '#E2E8F0', noteBkgColor: '#1E293B', noteTextColor: '#F1F5F9', noteBorderColor: t.icons[1],
      classText: '#F1F5F9',
    },
    flowchart: { htmlLabels: true, curve: 'basis', padding: 22, nodeSpacing: 40, rankSpacing: 50, wrappingWidth: 260 },
    sequence: { actorFontSize: 30, messageFontSize: 28, noteFontSize: 26, mirrorActors: false, actorMargin: 60, messageMargin: 50, width: 180, height: 70, boxMargin: 12 },
  }));
  execFileSync('mmdc', ['-i', inF, '-o', outF, '-c', cfgF, '-b', 'transparent'], { stdio: 'pipe' });
  return fs.readFileSync(outF, 'utf8').replace(/<\?xml[^>]*>/, '');
}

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

.flow{display:flex;flex-direction:column;gap:6px}
.flow{margin-top:10px}
.fl-step{display:flex;align-items:center;gap:28px;padding:24px 30px;border-radius:24px;background:rgba(15,23,42,.6);border:2px solid rgba(51,65,85,.6)}
.fl-n{flex:0 0 auto;width:64px;height:64px;border-radius:50%;border:2px solid;display:flex;align-items:center;justify-content:center;font-size:30px;font-weight:800}
.fl-t{font-size:32px;font-weight:700;color:#fff;line-height:1.25}
.fl-t em,.fl-d em,.cmp li em,.tl-text em,.bub em,.stat-l em,.note em{font-style:normal;color:${t.a};font-weight:600}
.fl-d{font-size:26px;color:#94A3B8;margin-top:4px;line-height:1.35}
.fl-arrow{display:flex;justify-content:flex-start;padding-left:46px;height:34px;align-items:center}
.fl-arrow svg{width:30px;height:30px;transform:rotate(90deg)}
.cmp{display:flex;gap:22px;align-items:stretch;position:relative}
.cmp-col{flex:1;min-width:0;border:2px solid;border-radius:26px;padding:36px 30px}
.cmp-h{font-size:40px;font-weight:800;letter-spacing:-.01em;margin-bottom:18px}
.cmp3 .cmp-h{font-size:32px}
.cmp ul{list-style:none;display:flex;flex-direction:column;gap:16px}
.cmp li{display:flex;gap:14px;font-size:31px;line-height:1.35;color:#CBD5E1}
.cmp3 li{font-size:26px}
.cmp li b{color:#fff}
.cmp li>span:first-child{flex:0 0 auto;font-weight:800}
.vs{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:76px;height:76px;border-radius:50%;background:#070B14;border:2px solid;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:24px;z-index:2}
.tl{position:relative;display:flex;flex-direction:column;gap:30px;padding-left:4px}
.tl:before{content:"";position:absolute;left:181px;top:20px;bottom:20px;width:3px;background:linear-gradient(${rgba(t.b, .6)},rgba(51,65,85,.5))}
.tl-row{display:flex;align-items:center;gap:30px}
.tl-time{flex:0 0 140px;text-align:right;font:600 26px "JetBrains Mono",monospace}
.tl-dot{flex:0 0 auto;width:22px;height:22px;border-radius:50%;position:relative;z-index:1}
.tl-text{flex:1;font-size:29px;line-height:1.35;color:#CBD5E1;padding:20px 26px;border-radius:20px;background:rgba(15,23,42,.6);border:2px solid rgba(51,65,85,.6)}
.tl-text b{color:#fff}
.tl-alert{border-color:rgba(251,113,133,.55);background:rgba(244,63,94,.1)}
.cd{border-radius:24px;overflow:hidden;border:2px solid}
.cd pre{border:0;border-radius:0;box-shadow:none;font-size:31px}
.cd-l{font:700 22px "JetBrains Mono",monospace;text-transform:uppercase;letter-spacing:.08em;padding:14px 30px}
.cd-bad{border-color:rgba(251,113,133,.5)}.cd-bad .cd-l{color:#FB7185;background:rgba(244,63,94,.12)}
.cd-good{border-color:rgba(52,211,153,.5)}.cd-good .cd-l{color:#34D399;background:rgba(16,185,129,.12)}
.note{font-size:31px;line-height:1.45;color:#CBD5E1}.note b{color:#fff}
.stat{text-align:center;padding:10px 0 18px}
.stat-v{font-size:220px;font-weight:800;letter-spacing:-.04em;line-height:1;background:linear-gradient(to right,${t.a},${t.b},${t.c});-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 0 40px ${rgba(t.b, .45)})}
.stat-l{font-size:38px;font-weight:600;color:#E2E8F0;margin-top:14px}
.chat{display:flex;flex-direction:column;gap:24px}
.msg{display:flex;flex-direction:column;max-width:88%}
.msg-u{align-self:flex-end;align-items:flex-end}
.who{font:600 20px "JetBrains Mono",monospace;text-transform:uppercase;letter-spacing:.1em;color:#94A3B8;margin:0 10px 8px}
.bub{font-size:28px;line-height:1.45;padding:24px 30px;border-radius:28px;color:#F1F5F9}
.bub b{color:#fff}
.msg-u .bub{background:linear-gradient(135deg,${rgba(t.orb1, .45)},${rgba(t.orb2, .45)});border:2px solid ${rgba(t.b, .5)};border-bottom-right-radius:8px}
.msg-ai .bub{background:rgba(15,23,42,.75);border:2px solid rgba(51,65,85,.7);border-bottom-left-radius:8px}
.mmd{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;padding:20px;border-radius:28px;background:rgba(15,23,42,.45);border:2px solid rgba(51,65,85,.5)}
.mmd{overflow:hidden}
.mmd svg{max-width:none!important;display:block}
</style></head><body>
<div class="bg"><div class="grid"></div><div class="orb o1"></div><div class="orb o2"></div><div class="orb o3"></div><div class="edge"></div></div>
<header>
<div class="badge"><i></i>${badge}</div>
<h1>${inline(spec.title || '')}</h1>
${spec.lead ? `<p class="lead">${inline(spec.lead)}</p>` : ''}
</header>
<section>${body}</section>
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
  // Diagramas Mermaid: escala el SVG para llenar el recuadro disponible.
  await page.evaluate(() => {
    const box = document.querySelector('.mmd');
    const svg = box && box.querySelector('svg');
    if (!svg) return;
    const vb = (svg.getAttribute('viewBox') || '').split(/[ ,]+/).map(Number);
    if (vb.length !== 4 || !vb[2] || !vb[3]) return;
    svg.removeAttribute('style');
    const bw = box.clientWidth - 48, bh = box.clientHeight - 48;
    const k = Math.min(bw / vb[2], bh / vb[3], 2.6);
    svg.setAttribute('width', Math.floor(vb[2] * k));
    svg.setAttribute('height', Math.floor(vb[3] * k));
  });
  // Si el contenido no entra, reduce la tipografía hasta que quepa.
  for (let i = 0; i < 8; i++) {
    const overflow = await page.evaluate(() => document.querySelector('section').scrollHeight > document.querySelector('section').clientHeight + 2);
    if (!overflow) break;
    await page.evaluate(() => {
      document.querySelectorAll('h1,.lead,.btxt,pre,.prompt p,.plabel,.fl-t,.fl-d,.cmp-h,.cmp li,.tl-text,.tl-time,.bub,.note,.stat-v,.stat-l').forEach(el => {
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
