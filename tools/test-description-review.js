// node --test tools/test-description-review.js
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const { snapshot, proposals } = require('../mechanics/short_text_proposals');
const { collect } = require('./list-description-choices');

const example = { id: 123, title: 'Карта', desc: 'Сейчас', enDesc: 'Current' };

test('only current and explicitly chosen texts enter the transfer list', () => {
  const values = { status: 'accept', ...snapshot(example) };
  const list = card => collect(card ? [card] : [], { 123: values });
  assert.equal(list(example).accept[0].desc, proposals[123][0]);
  assert.equal(list({ ...example, desc: 'Изменено' }).stale.length, 1);
  assert.equal(list({ ...example, enDesc: 'Changed' }).stale.length, 1);
  assert.equal(list({ ...example, tags: ['trash'] }).stale.length, 1);
  assert.equal(list(null).stale.length, 1);
  const [desc, enDesc] = values.proposal;
  assert.equal(list({ ...example, desc, enDesc }).applied.length, 1);
  values.proposal = ['Устарело', 'Outdated'];
  assert.equal(list(example).stale.length, 1);
  assert.deepEqual(list(example).accept, []);
  const note = { ...snapshot(example), status: 'custom', note: 'Сверить' };
  const result = collect([example], { 123: note });
  assert.equal(result.notes.length, 1);
  assert.deepEqual(result.custom, []);
});

test('applied custom wording tolerates copied card labels and line wrapping', () => {
  const decision = {
    ...snapshot(example),
    status: 'custom',
    text: 'Вмешательство · Выпад · Нане\u00adсите 2 раны.[NL]На Минамото не действует.'
  };
  const applied = { ...example, desc: 'Нанесите 2 раны.[NL]На {Минамото} не действует.' };
  assert.equal(collect([applied], { 123: decision }).applied.length, 1);
  assert.equal(collect([{ ...applied, desc: applied.desc.replace('2 раны', '3 раны') }], { 123: decision }).stale.length, 1);
});

test('the expanded Polearm label preserves previous review decisions', () => {
  const oldText = ['{Древковое}[NL]Любимое оружие {Таранага}.', "{Polearm} Favourite weapon of {Taranaga}."];
  const card = {
    id: 23, title: 'Нунти Бо', group: 'weapon',
    desc: 'Это {древковое} оружие. [NL]Любимое оружие {Таранага}.',
    enDesc: 'This is a {Polearm}. [NL]Favourite weapon of {Taranaga}.'
  };
  const applied = { status: 'accept', original: oldText, proposal: oldText };
  const kept = { status: 'keep', original: oldText, proposal: null };
  assert.equal(collect([card], { 23: applied }).applied.length, 1);
  assert.equal(collect([card], { 23: kept }).keep.length, 1);
  assert.equal(collect([{ ...card, desc: card.desc.replace('Таранага', 'Норио') }], { 23: applied }).stale.length, 1);
});

test('description choices survive restart, stay separate from art and reject stale edits', async t => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'card-reviews-'));
  const storage = path.join(temp, 'description-status.json');
  const art = path.join(temp, 'art-status.json');
  fs.writeFileSync(art, '{"123":"requires_redraw"}');
  let child;
  async function stop() {
    if (child?.exitCode === null && !child.killed) {
      const done = once(child, 'exit');
      child.kill();
      await done;
    }
  }
  t.after(async () => {
    await stop();
    for (const file of [storage, art]) if (fs.existsSync(file)) fs.unlinkSync(file);
    fs.rmdirSync(temp);
  });
  async function boot() {
    child = spawn(process.execPath, [path.join(__dirname, '../server/server.js'), '0'], {
      env: { ...process.env, CARDBOARD_DATA_DIR: temp }, windowsHide: true
    });
    const [line] = await once(child.stdout, 'data', { signal: AbortSignal.timeout(6000) });
    return 'http://127.0.0.1:' + /localhost:(\d+)/.exec(line.toString())[1];
  }
  let base = await boot();
  const api = '/api/description-status';
  const get = async () => (await fetch(base + api)).json();
  const save = (body, id = 123) => fetch(base + api + '/' + id, {
    method: 'PUT', body: JSON.stringify(body), headers: { 'Content-Type': 'application/json', Origin: 'null' }
  });
  const first = { status: 'accept', ...snapshot(example) };
  assert.deepEqual(await get(), {});
  assert.equal((await save({ ...first, status: 'wrong' })).status, 400);
  assert.equal((await save({ ...first, proposal: null })).status, 400);
  assert.equal((await save({ ...first, status: 'custom', note: ' ' })).status, 400);
  assert.equal((await save(first, 'bad-id')).status, 400);
  assert.equal((await save({ ...first, text: 'x'.repeat(17000) })).status, 400);
  assert.deepEqual(await get(), {});
  const { current } = await (await save(first)).json();
  assert.equal(current.status, 'accept');
  assert.equal((await save({ ...first, status: 'keep' })).status, 409);
  assert.equal((await save({ ...first, status: 'keep' }, 105)).status, 200);
  const manual = { ...first, revision: current.revision, status: 'custom', text: 'Свой текст', note: 'Проверить перевод' };
  const changed = await (await save(manual)).json();
  assert.equal(changed.current.text, manual.text);
  await stop();
  base = await boot();
  const records = await get();
  assert.deepEqual(records['123'], changed.current);
  assert.equal(records['105'].status, 'keep');
  assert.equal((await save({ status: 'pending', revision: current.revision })).status, 409);
  assert.equal((await save({ status: 'pending', revision: changed.current.revision })).status, 200);
  assert.deepEqual(Object.keys(await get()), ['105']);
  assert.equal(fs.readFileSync(art, 'utf8'), '{"123":"requires_redraw"}');
  assert.deepEqual(await (await fetch(base + '/api/art-status')).json(), { 123: 'requires_redraw' });
  assert.equal((await fetch(base + '/server/data/description-status.json')).status, 404);
  assert.equal((await fetch(base + api, { headers: { Origin: 'https://other.invalid' } })).status, 403);
  fs.writeFileSync(storage, '{');
  assert.equal((await save(first)).status, 500);
  assert.equal(fs.readFileSync(storage, 'utf8'), '{');
});
