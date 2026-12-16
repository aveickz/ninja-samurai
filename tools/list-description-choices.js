#!/usr/bin/env node
// Read-only handoff for description reviews. Never writes to the catalogue.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const review = require('../mechanics/short_text_proposals.js');

function collect(cards, decisions) {
  const byId = new Map(cards.map(c => [String(c.id), c]));
  const result = { accept: [], custom: [], notes: [], keep: [], stale: [], applied: [] };
  for (const [id, decision] of Object.entries(decisions)) {
    const card = byId.get(id);
    const item = { id: Number(id), title: card?.title || '(карты нет в колоде)' };
    const state = review.state(card, decision);
    if (state === 'accept') {
      const [desc, enDesc] = review.proposals[id];
      result.accept.push({ ...item, desc, enDesc });
    } else if (state === 'custom') {
      const section = decision.text ? result.custom : result.notes;
      section.push({ ...item, desc: decision.text, note: decision.note });
    } else if (state === 'stale') {
      result.stale.push({ ...item, previous: decision });
    } else {
      result[state].push(item);
    }
  }
  return result;
}

async function main() {
  const base = process.env.CARDBOARD_URL || 'http://127.0.0.1:8787';
  const response = await fetch(new URL('/api/description-status', base), { signal: AbortSignal.timeout(5000) });
  if (!response.ok) throw new Error('HTTP ' + response.status);
  const source = fs.readFileSync(path.resolve(__dirname, '../js/cards.js'), 'utf8');
  const cards = vm.runInNewContext(source + '\nCARDS');
  const result = collect(cards, await response.json());
  if (process.argv.includes('--json')) {
    console.log(JSON.stringify(result, null, 2));
    return;
  }
  const headings = {
    accept: 'Взять предложение', custom: 'Свой русский текст', notes: 'Только замечание',
    keep: 'Оставить текущий', stale: 'Нужна повторная проверка', applied: 'Уже в колоде'
  };
  for (const [key, items] of Object.entries(result)) {
    console.log(headings[key] + ' · ' + items.length);
    for (const item of items) {
      console.log('  № ' + item.id + ' ' + item.title);
      if (item.desc) console.log('    ' + item.desc);
      if (item.enDesc) console.log('    ' + item.enDesc);
      if (item.note) console.log('    Замечание · ' + item.note);
    }
  }
}

if (require.main === module) main().catch(e => {
  console.error('Нет доступа к решениям. Проверьте сервер картотеки.', e.message);
  process.exitCode = 1;
});
module.exports = { collect };
