// Локальный бэкенд картотеки: статусы арта + /health + раздача статики.
// Без зависимостей, только Node 18+.   Запуск: node server/server.js [порт]
//
//   GET /health              → {"ok":true,"uptime":12.3,"artStatuses":42}
//   GET /api/art-status      → {"1209":"ok","1210":"requires_redraw"}
//   PUT /api/art-status/:id  ← {"status":"ok"|"requires_redraw"|"pending"}
//   всё остальное            → файлы из корня репозитория (http://localhost:8787/app.html)
//
// Данные лежат в server/data/art-status.json (в git не попадают).
// CORS открыт, чтобы app.html работал и при открытии двойным кликом (file://).

const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const PORT = Number(process.argv[2] || process.env.PORT || 8787);
const ROOT = path.resolve(__dirname, '..');
const DATA_FILE = path.join(__dirname, 'data', 'art-status.json');
const STATUSES = new Set(['ok', 'requires_redraw', 'pending']);
const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp',
  '.svg': 'image/svg+xml', '.woff': 'font/woff', '.woff2': 'font/woff2',
  '.pdf': 'application/pdf', '.md': 'text/plain; charset=utf-8',
};

let statuses = {};
try { statuses = JSON.parse(fs.readFileSync(DATA_FILE, 'utf8')); } catch { /* пусто */ }

function save() {
  fs.mkdirSync(path.dirname(DATA_FILE), { recursive: true });
  const tmp = DATA_FILE + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(statuses, null, 2));
  fs.renameSync(tmp, DATA_FILE); // атомарно: падение посреди записи не бьёт файл
}

function send(res, code, body, type = 'application/json; charset=utf-8') {
  res.writeHead(code, {
    'Content-Type': type,
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, PUT, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Cache-Control': 'no-store',
  });
  res.end(typeof body === 'string' || Buffer.isBuffer(body) ? body : JSON.stringify(body));
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = '';
    req.on('data', (c) => { data += c; if (data.length > 4096) { reject(new Error('too large')); req.destroy(); } });
    req.on('end', () => resolve(data));
    req.on('error', reject);
  });
}

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  const p = decodeURIComponent(url.pathname);

  if (req.method === 'OPTIONS') return send(res, 204, '');

  if (p === '/health') {
    return send(res, 200, { ok: true, uptime: process.uptime(), artStatuses: Object.keys(statuses).length });
  }

  if (p === '/api/art-status' && req.method === 'GET') return send(res, 200, statuses);

  const m = p.match(/^\/api\/art-status\/(\d+)$/);
  if (m && req.method === 'PUT') {
    try {
      const { status } = JSON.parse(await readBody(req));
      if (!STATUSES.has(status)) return send(res, 400, { error: 'bad status' });
      if (status === 'pending') delete statuses[m[1]]; else statuses[m[1]] = status;
      save();
      return send(res, 200, { id: m[1], status });
    } catch (e) {
      return send(res, 400, { error: String(e.message || e) });
    }
  }

  if (req.method !== 'GET') return send(res, 405, { error: 'method not allowed' });

  // Статика. Не отдаём ничего за пределами корня репозитория и служебные папки.
  const file = path.resolve(ROOT, '.' + (p === '/' ? '/app.html' : p));
  const rel = path.relative(ROOT, file);
  if (rel.startsWith('..') || /^(\.git|server[\\/]data)([\\/]|$)/.test(rel)) return send(res, 404, { error: 'not found' });
  fs.readFile(file, (err, buf) => {
    if (err) return send(res, 404, { error: 'not found' });
    send(res, 200, buf, MIME[path.extname(file).toLowerCase()] || 'application/octet-stream');
  });
}).listen(PORT, '127.0.0.1', () => console.log(`Картотека: http://localhost:${PORT}/app.html  (health: /health)`));
