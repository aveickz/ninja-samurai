'use strict';
const { proposals, nonLongIds } = DescriptionReview;
const groups = {"weapon":"Оружие","trap":"Ловушки","defense":"Защита","intervention":"Вмешательства","stance":"Стойки","modifier":"Модификаторы","aoe":"Групповые действия","effect":"Эффекты","action":"Действия","aura":"Ауры","character":"Персонажи","role":"Роли"};
const highlights = [123,105,1141,59,1142,94,124,1122,107,81,1208,41];
const questions = {
  "56": "Слова «в любой момент» могут разрешать Блок в паузе, когда вмешательства запрещены. В главе «Защита» явно оговорено только исключение для Беззащитности. Оставил время розыгрыша как на карте.",
  "99": "В исходнике не назван тот, кто сбрасывает дополнительные карты. Вариант предполагает, что первый снятый эффект тоже лечит. Оба пункта стоит уточнить.",
  "145": "Вынес TODO из текста для печати. Возможность заменить лечение уроном помечена в правилах как черновик. Цена и лимиты пока не определены."
};
const notes = {
  "4": "Карта берётся для себя или союзника даже при нулевой силе. Условие — успешная атака.",
  "43": "Две раны от ловушки, три у Иё. Число уже включает её бонус.",
  "52": "Усивака отдельно берёт карты за полученные раны по своей способности.",
  "59": "Один бонус за каждый добор из колоды. Обмен, набор и эффекты входят в него.",
  "62": "Лечение доступно только в свой ход.",
  "70": "Сохранены ограничения по фракции, оружию и всем трём способам ответить на атаку.",
  "88": "Здесь игрок теряет жизнь. Это важно для способностей, которые срабатывают только на раны.",
  "91": "Две карты за убийство и два победных очка у ниндзя остаются разными наградами.",
  "93": "Отравление происходит при наложении. Яд можно снять, пока сам эффект остаётся.",
  "96": "Это незавершённый черновик. Вариант передаёт только записанное условие.",
  "105": "Васаби действует на одного игрока. Если его сыграли с Имбирём, обе карты действуют на этого игрока.",
  "107": "В стойке Капеллана 3 жизни — итог самой Перевязки. Манасэ лечит и себя.",
  "109": "Союзники могут сбросить до двух карт каждый. Все карты из колоды берёт тот, кто сыграл Саке.",
  "114": "Проверяйте полное здоровье до лечения. При полном здоровье две карты берёт сыгравший Передышку.",
  "118": "Срок хранения взят из главы «Партия». Очко даёт только карта, оставшаяся в руке к концу игры.",
  "125": "Условие «на пороге смерти» проверяется у того, кто принимает атаку.",
  "132": "Кровопийца забирает жизнь и при отравлении также передаёт яд.",
  "138": "За себя Хандзо получает рану, за союзника тратит жизнь. Это разные события.",
  "139": "Перестановка и передача ловушки делят один лимит на ход.",
  "140": "Две строки «раз в свой ход» оставлены намеренно. За ход можно применить обе способности.",
  "146": "Иммунитет касается потери жизней от яда. Минамото всё ещё может быть отравлена.",
  "319": "Атакующий забирает сыгранную карту защиты. Удар остаётся отражённым.",
  "321": "Атакует союзник. Запрет на модификатор касается Сайхая, а оружие союзника можно усилить.",
  "327": "Эта версия снята. Служебные пометки остаются в исходнике.",
  "1030": "Снятая версия. В колоде сейчас другая карта с таким же названием, № 1213.",
  "1136": "При 2 жизнях из 6 обычная цель получит 4. Для Усиваки 2 жизни уже означают порог смерти, поэтому он лечится полностью.",
  "1142": "Ограничение «кроме атаки» заменяет перечень примеров. Добор от Стратега происходит до одновременного розыгрыша.",
  "1200": "Первая карта даёт базовый бонус. Пары считаются только из добавленных карт.",
  "1201": "Считаются только пары сверх первой защиты. Ограничение в 1 рану сохраняется.",
  "1208": "Обмен, выравнивание и перенос жизней уже отделены от лечения в правилах, в главе «Персонажи» у Манасэ.",
  "1211": "Обмен доступен только в свой ход и с согласия второго участника.",
  "1212": "При трёх живых в команде после первой карты нужно добавить ещё 3 для бонуса +2 и ещё 3 для +3."
};
$(function () {
const params = new URLSearchParams(location.search);
const get = id => document.getElementById(id);
const cardsById = new Map(CARDS.map(card => [card.id, card]));

function proposedCard(card) {
  const proposal = proposals[card.id];
  return proposal ? { ...card, desc: proposal[0], enDesc: proposal[1] } : card;
}

if (params.has('embed')) {
  const card = cardsById.get(Number(params.get('embed')));
  const language = params.get('lang') === 'en' ? 'en' : 'ru';
  document.body.classList.add('embed-mode');
  if (card) {
    document.body.replaceChildren(CardPreview.build(params.get('draft') === '1' ? proposedCard(card) : card, language));
    document.fonts.ready.then(() => CardPreview.layout(document.body));
  } else {
    document.body.textContent = 'Карта не найдена.';
  }
  return;
}

const esc = s => String(s).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const plain = s => s.replace(/\[NL\]/g,' ').replace(/[{}]/g,'').replace(/-(ИЛИ|OR)-/g,'$1').replace(/\s+/g,' ').trim();
const norm = s => s.toLowerCase().replace(/ё/g,'е');
const trash = c => (c.tags || []).includes('trash');
const eligible = c => !trash(c) && !!c.desc;
const shortBatch = document.body.dataset.descriptionBatch === 'non-long';
const reviewCards = shortBatch ? CARDS.filter(c => eligible(c) && nonLongIds.includes(c.id)) : CARDS;
const initialCollection = shortBatch ? 'texts' : 'long';
const canAccept = c => !!proposals[c.id] &&
  (c.desc !== proposals[c.id][0] || c.enDesc !== proposals[c.id][1]);
const longMinimum = 5;
const lineCountsByLanguage = new Map();
const descriptionLines = card => lineCountsByLanguage.get(lang)?.get(card.id) ?? 0;
const collections = {
  long:['Long',c=>eligible(c) && descriptionLines(c) >= longMinimum],
  texts:['Все описания',eligible],
  edits:['Есть предложение',c=>eligible(c) && canAccept(c)],
  pick:['Примеры',c=>highlights.includes(c.id)],
  ask:['Нужна сверка',c=>!!questions[c.id]],
  none:['Без варианта',c=>eligible(c) && !proposals[c.id]],
  blank:['Без описания',c=>!trash(c) && !c.desc],
  trash:['Корзина',trash],
  all:['Все записи',()=>true]
};
const views = {
  all:'Все', pending:'Без решения', accept:'Взять', keep:'Оставить',
  custom:'Своё', stale:'Проверить заново', applied:'В колоде'
};
const api = (location.protocol==='file:' ? 'http://localhost:8787' : location.origin) + '/api/description-status';
const writing=new Set(), errors=new Map();
let reviews={}, online=false, loaded=false, loading=false, editing=null, writeVersion=0;
let view='all', lang=params.get('lang')==='en'?'en':'ru';
const nameOf = c => lang === 'en' && c.enTitle ? c.enTitle : c.title;
const before = c => (lang === 'en' && c.enDesc ? c.enDesc : c.desc) || '';
const after = c => before(proposedCard(c));
const lengthOf = (c,read) => plain(read(c)).length;
const saved = c => lengthOf(c,before) - lengthOf(c,after);
const priority = c => highlights.includes(c.id) ? highlights.indexOf(c.id) : highlights.length + (canAccept(c)?0:1);
const order = Object.keys(groups);
const byGroup = (a,b) => order.indexOf(a.group)-order.indexOf(b.group);
const sorts = {
  pick:(a,b)=>priority(a)-priority(b)||byGroup(a,b),
  long:(a,b)=>descriptionLines(b)-descriptionLines(a)||lengthOf(b,before)-lengthOf(a,before),
  saved:(a,b)=>saved(b)-saved(a),
  deck:byGroup,
  id:(a,b)=>a.id-b.id
};

async function measureDescriptions(language) {
  if (lineCountsByLanguage.has(language)) return;
  lineCountsByLanguage.set(language, null);
  const area = document.createElement('div');
  area.className = 'description-measure';
  area.setAttribute('aria-hidden', 'true');
  for (const card of reviewCards) {
    if (card.desc || card.enDesc) area.append(CardPreview.buildDescription(card, language));
  }
  document.body.append(area);
  const descriptions = area.querySelectorAll('.card-desc');
  // Запускаем раскладку, чтобы браузер запросил шрифты описаний.
  descriptions[0]?.getBoundingClientRect();
  await document.fonts.ready;

  const counts = new Map();
  for (const description of descriptions) {
    // У разделителя «ИЛИ» свой блок. Считаем строки внутри вариантов текста.
    const parts = description.classList.contains('card-desc--split')
      ? description.querySelectorAll('.card-desc-part')
      : [description];
    let lines = 0;
    for (const part of parts) {
      const lineHeight = parseFloat(getComputedStyle(part).lineHeight);
      lines += Math.round(part.getBoundingClientRect().height / lineHeight);
    }
    counts.set(Number(description.closest('[data-card-id]').dataset.cardId), lines);
  }
  area.remove();
  lineCountsByLanguage.set(language, counts);
  if (lang === language) render();
}

function state(c){
  if(!eligible(c) || !loaded) return '';
  return DescriptionReview.state(c,reviews[c.id]);
}

function connection(){
  get('connection').dataset.online=online;
  get('refresh').disabled=loading||writing.size>0;
  get('offline').hidden=online || (!loaded && loading);
  get('status').textContent=writing.size ? 'Сохранение…' : online ?
    '● Сервер на связи' : loading ? 'Подключение…' : '● Нет связи';
  document.querySelectorAll('button[data-choice]').forEach(btn=>{
    btn.disabled=!online||writing.has(Number(btn.closest('.review-pair').dataset.id));
  });
}

async function request(options={}){
  const res=await fetch(api+(options.id?'/'+options.id:''),{
    cache:'no-store',signal:AbortSignal.timeout(6000),
    ...(options.body ? {method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(options.body)} : {})
  });
  const result=await res.json();
  if (res.status===409) return {conflict:true,current:result.current};
  if (!res.ok || !result || typeof result!=='object' || Array.isArray(result)) throw new Error('HTTP '+res.status);
  return result;
}

async function loadReviews(){
  if(loading || writing.size || editing) return;
  loading=true;
  const version=writeVersion;
  connection();
  try{
    const next=await request();
    // A user may have started writing while this GET was in flight.
    if(editing || version!==writeVersion) return;
    const updated=!loaded || !online || JSON.stringify(next)!==JSON.stringify(reviews);
    if(!online)errors.clear();
    reviews=next;
    loaded=online=true;
    if(updated) updateDecisions();
  } catch {
    if(version===writeVersion)online=false;
  } finally {
    loading=false;
    connection();
  }
}

async function choose(c,status,fields={}){
  if(writing.has(c.id)) return false;
  const previous=reviews[c.id];
  if(status!=='custom' && previous?.status==='custom' &&
     !confirm('Заменить своё решение? Сохранённый текст и замечание будут удалены.')) return false;
  writing.add(c.id);
  writeVersion++;
  errors.delete(c.id);
  connection();
  let success=false;
  try {
    const body={status,revision:previous?.revision||null,...DescriptionReview.snapshot(c),...fields};
    const result=await request({id:c.id,body});
    if(result.current) reviews[c.id]=result.current;
    else delete reviews[c.id];
    online=true;
    if(result.conflict) errors.set(c.id,'В другой вкладке уже принято решение. Проверьте его и повторите выбор.');
    else success=true;
  } catch {
    errors.set(c.id,'Сохранение не подтверждено. Обновите решения и попробуйте ещё раз.');
    online=false;
  } finally {
    writing.delete(c.id);
    updateDecisions(c.id);
    connection();
  }
  return success;
}

const editor=get('editor');
function openEditor(c){
  editing=c;
  const last=reviews[c.id];
  get('editor-heading').textContent=c.title+' · № '+c.id;
  get('draft').value=(last?.text||'').replaceAll('[NL]','\n');
  get('note').value=last?.note||'';
  get('edit-error').textContent='';
  get('use-proposal').hidden=!canAccept(c);
  editor.showModal();
}
get('use-current').onclick=()=>{get('draft').value=editing.desc.replaceAll('[NL]','\n')};
get('use-proposal').onclick=()=>{get('draft').value=proposals[editing.id][0].replaceAll('[NL]','\n')};
get('cancel').onclick=()=>editor.close();
editor.oncancel=e=>{if(writing.has(editing?.id))e.preventDefault()};
editor.onclose=()=>{editing=null};
get('edit-form').onsubmit=async e=>{
  e.preventDefault();
  const text=get('draft').value.trim().replace(/\r?\n/g,'[NL]'), note=get('note').value.trim();
  if(!text && !note){get('edit-error').textContent='Введите текст или замечание.';return}
  if(text.length>2000){get('edit-error').textContent='Текст с разметкой длиннее 2 000 знаков.';return}
  get('edit-error').textContent='Сохранение…';
  editor.querySelectorAll('button,textarea').forEach(el=>el.disabled=true);
  const ok=await choose(editing,'custom',{text,note});
  editor.querySelectorAll('button,textarea').forEach(el=>el.disabled=false);
  if(ok) editor.close();
  else get('edit-error').textContent=errors.get(editing.id);
};

const enlarged = get('enlarged');
function enlarge(card, language, label) {
  get('enlarged-heading').textContent = nameOf(card) + ' · ' + label;
  get('enlarged-face').replaceChildren(CardPreview.build(card, language));
  enlarged.showModal();
  CardPreview.layout(enlarged);
}
enlarged.addEventListener('close', () => get('enlarged-face').replaceChildren());

function paint(row, card) {
  if (!eligible(card)) return;
  const selected = state(card);
  const record = reviews[card.id];
  row.dataset.state = selected;
  row.querySelectorAll('button[data-choice]').forEach(button => {
    const key = button.dataset.choice;
    button.disabled = !online || writing.has(card.id);
    if (key === 'pending') {
      button.hidden = !record;
    } else {
      button.setAttribute('aria-pressed', String(selected === key));
    }
  });

  const message = row.querySelector('.choice-feedback');
  message.classList.toggle('problem', errors.has(card.id));
  const savedLabels = {
    keep: 'Оставить текущий текст',
    accept: 'Взять предложение',
    custom: record?.text ? 'Свой текст сохранён' : 'Замечание сохранено',
    stale: 'Тексты изменились',
    applied: 'Уже в колоде'
  };
  message.textContent = errors.get(card.id) || savedLabels[selected] || '';

  const box = row.querySelector('.review-text');
  box.replaceChildren();
  function showText(label, value) {
    const paragraph = document.createElement('p');
    const heading = document.createElement('strong');
    heading.textContent = label;
    paragraph.append(heading, document.createElement('br'), value.replaceAll('[NL]', '\n'));
    box.append(paragraph);
  }
  if (selected === 'stale') {
    const previous = record.status === 'accept' ? record.proposal : record.original;
    showText('Предыдущий выбор · ' + views[record.status], previous[lang === 'ru' ? 0 : 1]);
  }
  if (record?.text) {
    showText('Ваш текст · RU', record.text);
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'preview-custom';
    button.textContent = 'Превью своего текста';
    button.onclick = () => enlarge({ ...card, desc: record.text }, 'ru', 'Свой текст');
    box.append(button);
  }
  if (record?.note) showText('Замечание', record.note);
}

function variantLabel(version) {
  if (version === 'before') return lang === 'en' ? 'Before' : 'До';
  return lang === 'en' ? 'After' : 'После';
}

function buildPair(card) {
  const { id } = card;
  const title = esc(nameOf(card));
  const row = document.createElement('article');
  const comment = questions[id] || notes[id];
  const editable = eligible(card);
  const hasProposal = canAccept(card);
  const catalogueUrl = 'app.html?embed=' + id + (lang === 'en' ? '&amp;lang=en' : '');
  const metadata = esc(groups[card.group]) + ' · № ' + id + (trash(card) ? ' · Корзина' : '');
  const beforeHint = get('collection').value === 'long' ? descriptionLines(card) + ' строк' : 'Текущий текст';
  let afterHint = 'Предложение';
  if (!proposals[id]) afterHint = 'Без предложения';
  else if (!hasProposal) afterHint = 'Тот же текст';
  else if (before(card) === after(card)) afterHint = 'Тот же текст на этом языке';
  row.className = 'review-pair';
  row.dataset.id = id;
  row.setAttribute('aria-labelledby', 'pair-name-' + id);
  row.innerHTML = `
    <header class="pair-heading">
      <div>
        <h2 class="pair-name" id="pair-name-${id}" lang="${lang}">${title}</h2>
        <p class="pair-meta">${metadata}</p>
      </div>
      <p class="choice-feedback" role="status"></p>
    </header>
    <div class="pair-grid">
      <section class="variant" data-variant="before" aria-label="${variantLabel('before')}">
        <p class="variant-heading"><strong class="variant-label" lang="${lang}">${variantLabel('before')}</strong><span class="variant-hint">${beforeHint}</span></p>
        <div class="face-slot"><button type="button" class="face-open" aria-label="Увеличить · ${title} · ${variantLabel('before')}"></button></div>
        ${editable ? '<div class="variant-action"><button type="button" data-choice="keep">Оставить текущий</button></div>' : ''}
      </section>
      <section class="variant" data-variant="after" aria-label="${variantLabel('after')}">
        <p class="variant-heading"><strong class="variant-label" lang="${lang}">${variantLabel('after')}</strong><span class="variant-hint">${afterHint}</span></p>
        <div class="face-slot"><button type="button" class="face-open" aria-label="Увеличить · ${title} · ${variantLabel('after')}"></button></div>
        ${editable && hasProposal ? '<div class="variant-action"><button type="button" data-choice="accept">Взять предложение</button></div>' : ''}
      </section>
    </div>
    <div class="pair-footer">
      ${editable ? '<button type="button" data-choice="custom">Свой вариант…</button><button type="button" class="clear-choice" data-choice="pending" hidden>Снять отметку</button>' : ''}
      <a href="${catalogueUrl}" target="_blank" rel="noopener">В картотеке ↗</a>
    </div>
    ${comment ? '<p class="pair-note' + (questions[id] ? ' check' : '') + '">' + (questions[id] ? '<strong>Нужна сверка.</strong> ' : '') + esc(comment) + '</p>' : ''}
    <div class="review-text"></div>`;
  row.querySelectorAll('button[data-choice]').forEach(button => {
    button.onclick = () => {
      const key = button.dataset.choice;
      if (key === 'custom') openEditor(card);
      else if (key === 'pending' || key !== state(card)) choose(card, key);
    };
  });

  const original = row.querySelector('[data-variant=before] .face-open');
  const proposed = row.querySelector('[data-variant=after] .face-open');
  original.onclick = () => enlarge(card, lang, variantLabel('before'));
  proposed.onclick = () => enlarge(proposedCard(card), lang, variantLabel('after'));
  paint(row, card);
  return row;
}

const visiblePairs = new IntersectionObserver(entries => {
  for (const { target, isIntersecting } of entries) {
    if (!isIntersecting || !target.isConnected) continue;
    const card = cardsById.get(Number(target.dataset.id));
    const original = target.querySelector('[data-variant=before] .face-slot');
    const proposed = target.querySelector('[data-variant=after] .face-slot');
    if (!original.querySelector('.card-item')) {
      original.prepend(CardPreview.build(card, lang));
      proposed.prepend(CardPreview.build(proposedCard(card), lang));
      CardPreview.layout(target);
    }
    visiblePairs.unobserve(target);
  }
}, { rootMargin: '520px 0px' });

let layoutFrame = 0;
function schedulePreviewLayout() {
  if (layoutFrame) return;
  layoutFrame = requestAnimationFrame(() => {
    layoutFrame = 0;
    CardPreview.layout(get('compare'));
    if (enlarged.open) CardPreview.layout(enlarged);
  });
}
document.fonts.addEventListener('loadingdone', schedulePreviewLayout);
window.addEventListener('resize', schedulePreviewLayout);
function selection(){
  const query=norm(get('q').value.trim().replace(/^[№#]\s*/,'')), group=get('group').value;
  const collection = get('collection').value;
  const pendingCount = collection === 'long' && !lineCountsByLanguage.get(lang);
  const src=reviewCards.filter(c=>{
    if(group && group!==c.group) return false;
    if(!query) return true;
    if(/^\d+$/.test(query)) return String(c.id)===query;
    return norm([c.title,c.enTitle,c.desc,c.enDesc,...(proposals[c.id]||[]),reviews[c.id]?.text,reviews[c.id]?.note]
      .filter(Boolean).map(plain).join(' ')).includes(query);
  });
  const subset=src.filter(collections[collection][1]);
  for(const opt of get('collection').options){
    const [label,match]=collections[opt.value];
    const count = opt.value === 'long' && !lineCountsByLanguage.get(lang) ? '…' : src.filter(match).length;
    opt.textContent=label+' · '+count;
  }
  for(const tab of get('tabs').children){
    const key=tab.dataset.key;
    const count=key==='all'?subset.length:subset.filter(c=>state(c)===key).length;
    tab.setAttribute('aria-pressed',String(key===view));
    tab.querySelector('small').textContent=!pendingCount && (key==='all' || loaded) ? count : '—';
    tab.disabled=key!=='all' && !loaded;
    tab.hidden=['applied','stale'].includes(key) && !count && view!==key;
  }
  for(const key of ['ru','en'])get(key).setAttribute('aria-pressed',String(key===lang));
  const live=reviewCards.filter(eligible);
  const done=live.filter(c=>['accept','keep','custom','applied'].includes(state(c))).length;
  get('count').textContent=(loaded?done:'—')+' из '+live.length;
  get('progress').max=live.length;
  if(loaded)get('progress').value=done;
  const result=subset.filter(c=>view==='all'||state(c)===view).sort(sorts[get('sort').value]);
  get('compare').hidden=!result.length;
  get('empty').hidden=pendingCount||!!result.length;
  get('caption').textContent=pendingCount ? 'Считаю строки в рамках…' : 'В списке '+result.length+' · '+(
    collection==='trash'?'Снятые карты доступны только для просмотра':
    view==='stale'?'Проверьте изменившиеся тексты и заново выберите вариант':
    collection==='long'?'От '+longMinimum+' строк на стороне «До»':
    'Нажмите для увеличения');
  return result;
}
function render(cards = selection()) {
  const list = get('compare');
  visiblePairs.disconnect();
  list.replaceChildren(...cards.map(buildPair));
  Array.from(list.children).forEach(row => visiblePairs.observe(row));
}
function updateDecisions(id) {
  const cards = selection();
  const rows = get('compare').children;
  if (rows.length !== cards.length || cards.some((card, i) => Number(rows[i].dataset.id) !== card.id)) {
    render(cards);
  } else {
    cards.forEach((card, i) => {
      if (!id || card.id === id) paint(rows[i], card);
    });
  }
}
for(const [key,label] of Object.entries(views)){
  const tab=document.createElement('button');
  tab.dataset.key=key;
  tab.innerHTML=label+'<small></small>';
  tab.onclick=()=>{view=key;render();window.scrollTo(0,0)};
  get('tabs').append(tab);
}
for(const [key,[label]] of Object.entries(collections))get('collection').add(new Option(label,key));
for (const [key, label] of Object.entries(groups)) {
  if (!shortBatch || reviewCards.some(card => card.group === key)) get('group').add(new Option(label, key));
}
get('q').oninput=()=>{
  if (!shortBatch && get('collection').value !== 'long') get('collection').value=get('q').value.trim()?'all':'texts';
  render();
};
get('sort').onchange=render;
get('group').onchange=()=>{if(get('group').value==='role'){view='all';get('collection').value='all'}render()};
get('collection').onchange=()=>{view='all';render()};
get('reset').onclick=()=>{get('q').value='';get('group').value='';get('collection').value=initialCollection;get('sort').value='long';view='all';render()};
for (const key of ['ru', 'en']) {
  get(key).onclick = () => {
    if (lang === key) return;
    lang = key;
    render();
    measureDescriptions(lang);
  };
}
get('collection').value = initialCollection;
if (params.has('card')) {
  if (!shortBatch) get('collection').value = 'all';
  get('q').value = params.get('card');
} else {
  get('sort').value = 'long';
}
get('refresh').onclick=loadReviews;
render();
measureDescriptions(lang);
loadReviews();
window.addEventListener('focus',loadReviews);
setInterval(()=>{if(!document.hidden)loadReviews()},15000);
});
