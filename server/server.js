// Локальный бэкенд картотеки: проверка арта и описаний, /health, статика.
// Без зависимостей, только Node 18+.   Запуск: node server/server.js [порт]
//
//   GET /health              → {"ok":true,"uptime":12.3,"artStatuses":42,"descriptionStatuses":7}
//   GET /api/art-status      → {"1209":"ok","1210":"requires_redraw"}
//   PUT /api/art-status/:id  ← {"status":"ok"|"requires_redraw"|"pending"}
//   GET /api/description-status      → решения по описаниям, по ID карты
//   PUT /api/description-status/:id  ← решение или сброс (pending)
//   всё остальное            → файлы из корня репозитория (http://localhost:8787/app.html)
//
// Решения лежат в server/data/ (в git не попадают). Сервер не меняет колоду.
// CORS открыт, чтобы app.html работал и при открытии двойным кликом (file://).

const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { randomUUID } = require('node:crypto');

const PORT = Number(process.argv[2] || process.env.PORT || 8787);
const ROOT = path.resolve(__dirname, '..');
const DATA_DIR = process.env.CARDBOARD_DATA_DIR || path.join(__dirname, 'data');
const DATA_FILE = path.join(DATA_DIR, 'art-status.json');
const DESCRIPTION_FILE = path.join(DATA_DIR, 'description-status.json');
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

function save(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const tmp = file + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2));
  fs.renameSync(tmp, file); // атомарно: падение посреди записи не бьёт файл
}

// Читаем актуальный файл перед изменением. Повреждённые решения не затираем.
function readDescriptions() {
  try {
    const data = JSON.parse(fs.readFileSync(DESCRIPTION_FILE, 'utf8'));
    if (!data || typeof data !== 'object' || Array.isArray(data)) throw new Error('bad description data');
    return data;
  } catch (e) {
    if (e.code === 'ENOENT') return {};
    throw e;
  }
}

function isPair(value) {
  return Array.isArray(value) && value.length === 2 &&
    value.every(s => typeof s === 'string' && s.length <= 2048);
}

function saveDescription(res, id, body) {
  const { status, original, proposal, text = '', note = '', revision = null } = body || {};
  if (!['accept', 'keep', 'custom', 'pending'].includes(status)) {
    return send(res, 400, { error: 'bad status' });
  }
  const data = readDescriptions();
  // Две открытые вкладки не должны молча затереть решения друг друга.
  if ((data[id]?.revision ?? null) !== revision) {
    return send(res, 409, { error: 'changed', current: data[id] || null });
  }
  if (status === 'pending') {
    delete data[id];
  } else {
    if (!isPair(original) || !(proposal === null || isPair(proposal)) ||
        (status === 'accept' && !proposal?.[0].trim()) ||
        typeof text !== 'string' || typeof note !== 'string' || text.length > 2000 || note.length > 2000 ||
        (status === 'custom' && !text.trim() && !note.trim())) {
      return send(res, 400, { error: 'bad description' });
    }
    data[id] = {
      status, original, proposal,
      ...(status === 'custom' ? { text: text.trim(), note: note.trim() } : {}),
      revision: randomUUID(), updatedAt: new Date().toISOString()
    };
  }
  save(DESCRIPTION_FILE, data);
  return send(res, 200, { id, current: data[id] || null });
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

function readBody(req, max = 4096) {
  return new Promise((resolve, reject) => {
    let data = '';
    req.setEncoding('utf8');
    req.on('data', (c) => {
      if (data.length <= max) data += c;
      if (data.length > max) reject(new Error('too large'));
    });
    req.on('end', () => resolve(data));
    req.on('error', reject);
  });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  let p;
  try { p = decodeURIComponent(url.pathname); }
  catch { return send(res, 400, { error: 'bad path' }); }

  if (p === '/api/description-status' || p.startsWith('/api/description-status/')) {
    const origin = req.headers.origin;
    if (origin && origin !== 'null' && !/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin)) {
      return send(res, 403, { error: 'local origins only' });
    }
    if (req.method === 'OPTIONS') return send(res, 204, '');
    const id = p.match(/^\/api\/description-status\/([1-9]\d{0,8})$/)?.[1];
    try {
      if (p === '/api/description-status' && req.method === 'GET') return send(res, 200, readDescriptions());
      if (!id || req.method !== 'PUT') return send(res, 400, { error: 'bad request' });
      let body;
      try { body = JSON.parse(await readBody(req, 16384)); }
      catch { return send(res, 400, { error: 'invalid body' }); }
      return saveDescription(res, id, body);
    } catch (e) {
      console.error('[descriptions]', e.message);
      return send(res, 500, { error: 'description storage unavailable' });
    }
  }

  if (req.method === 'OPTIONS') return send(res, 204, '');

  if (p === '/health') {
    let descriptionStatuses = null;
    try { descriptionStatuses = Object.keys(readDescriptions()).length; }
    catch { /* Сбой хранилища описаний не мешает проверке арта. */ }
    return send(res, 200, { ok: true, uptime: process.uptime(), artStatuses: Object.keys(statuses).length, descriptionStatuses });
  }

  if (p === '/api/art-status' && req.method === 'GET') return send(res, 200, statuses);

  const m = p.match(/^\/api\/art-status\/(\d+)$/);
  if (m && req.method === 'PUT') {
    try {
      const { status } = JSON.parse(await readBody(req));
      if (!STATUSES.has(status)) return send(res, 400, { error: 'bad status' });
      if (status === 'pending') delete statuses[m[1]]; else statuses[m[1]] = status;
      save(DATA_FILE, statuses);
      return send(res, 200, { id: m[1], status });
    } catch (e) {
      return send(res, 400, { error: String(e.message || e) });
    }
  }

  if (req.method !== 'GET') return send(res, 405, { error: 'method not allowed' });

  // Статика. Не отдаём ничего за пределами корня репозитория и служебные папки.
  const file = path.resolve(ROOT, '.' + (p === '/' ? '/app.html' : p));
  const rel = path.relative(ROOT, file);
  if (rel.startsWith('..') || path.isAbsolute(rel) || /^(\.git|server[\\/]data)([\\/]|$)/i.test(rel)) return send(res, 404, { error: 'not found' });
  fs.readFile(file, (err, buf) => {
    if (err) return send(res, 404, { error: 'not found' });
    send(res, 200, buf, MIME[path.extname(file).toLowerCase()] || 'application/octet-stream');
  });
});
server.listen(PORT, '127.0.0.1', () => console.log(`Картотека: http://localhost:${server.address().port}/app.html  (health: /health)`));
