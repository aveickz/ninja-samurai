$(function () {

  // ── Мета типов ────────────────────────────────────────────────────
  // label — русская подпись, labelEn — английская. Выбор между ними
  // делает typeLabel() по текущему LANG (см. секцию «Язык интерфейса»).
  var TYPE_META = {
    action:       { label: 'Действие',      labelEn: 'Action',       color: '#FFDDDD' },
    weapon:       { label: 'Оружие',        labelEn: 'Weapon',       color: '#ED1C24' },
    trap:         { label: 'Ловушка',       labelEn: 'Trap',         color: '#5f8598' },
    character:    { label: 'Персонаж',      labelEn: 'Character',    color: '#ddd' },
    modifier:     { label: 'Модификатор',   labelEn: 'Modifier',     color: '#ED1C24' },
    defense:      { label: 'Защита',        labelEn: 'Defense',      color: '#dca300' },
    stance:       { label: 'Стойка',        labelEn: 'Stance',       color: '#A78B6B' },
    effect:       { label: 'Эффект',        labelEn: 'Effect',       color: '#FFDDDD' },
    intervention: { label: 'Вмешательство', labelEn: 'Intervention', color: '#3B8476' },
    aoe:          { label: 'Групповая',     labelEn: 'Group',        color: '#FFDDDD' },
    role:         { label: 'Роль',          labelEn: 'Role',         color: '#9c6ec0' },
    aura:         { label: 'Аура',          labelEn: 'Aura',         color: '#93a32e' }
  };

  var ALL_TYPES = Object.keys(TYPE_META);

  // Типы, для которых показывается блок-метка над описанием
  var BLOCK_TYPES = ['trap', 'stance', 'modifier', 'intervention', 'defense', 'effect', 'aura'];

  // ── Цвета верхней плашки по группе ───────────────────────────────
  var GROUP_TITLE_COLOR = {
    defense:      '#dca300',
    trap:         '#43525A',
    weapon:       '#2E2A28',
    stance:       '#A78B6B',
    modifier:     '#ED1C24',
    aoe:          '#165E83',
    aura:     '#93a32e',
    effect:       '#5B4A7E',
    intervention: '#3B8476',
    character:    '#ddd',
    role:         '#5d3c75',
    action:       '#2E2A28',
    trash:        '#3a3a3a'
  };

  // ── Порядок и названия групп ──────────────────────────────────────
  // role идёт первой — это мета-карта (кто играет), не часть колоды.
  var GROUP_ORDER = [
    'weapon', 'trap', 'defense', 'stance', 'modifier',
    'aoe', 'aura', 'effect', 'action', 'intervention',  'character', 'role',
  ];

  var GROUP_LABELS = {
    weapon:       'Оружие',
    trap:         'Ловушки',
    defense:      'Защита',
    stance:       'Стойки',
    modifier:     'Модификаторы',
    aoe:          'Групповые',
    effect:       'Эффекты',
    action:       'Действия',
    intervention: 'Вмешательства',
    role:         'Роли',
    aura:         'Аура',
    character:    'Персонажи',
    demo:         'Демо',
    trash:        'Корзина'
  };

  var GROUP_LABELS_EN = {
    weapon:       'Weapons',
    trap:         'Traps',
    defense:      'Defense',
    stance:       'Stances',
    modifier:     'Modifiers',
    aoe:          'Group Cards',
    effect:       'Effects',
    action:       'Actions',
    intervention: 'Interventions',
    role:         'Roles',
    aura:         'Auras',
    character:    'Characters',
    demo:         'Demo',
    trash:        'Trash'
  };

  // ── Псевдо-группа «Демо» ──────────────────────────────────────────
  // Оставшиеся альтернативные арты. Версии, уже перенесённые в основную
  // картотеку, здесь не дублируются.
  var DEMO_ART = {
    135: 'cards/card_135_usivaka.png',
    138: 'cards/demo/card_138_hanzo.png',
    139: 'cards/card_140_iyo.png',
  };

  // ── Игровые / неигровые карты ────────────────────────────────────
  // Карты групп role и character не разыгрываются — это мета-карты:
  // role обозначает сторону игрока, character — фон для персонажа.
  // В статистике процент рассчитывается только от игровых карт,
  // а сами неигровые группы выводятся отдельной секцией.
  var NON_PLAYABLE_GROUPS = ['role', 'character'];

  /**
   * Является ли карта игровой (учитывается в основном пуле колоды).
   * Вычисляемое на лету свойство — не храним в данных карточки.
   */
  function isPlayable(card) {
    return NON_PLAYABLE_GROUPS.indexOf(card.group) === -1;
  }

  // ── Состояние фильтра ─────────────────────────────────────────────
  // activeMode: null = все, '__poison__' = яд, '__print__' = на печать,
  //             или строка типа ('weapon', 'trap', …)
  var activeMode = null;

  // ── Язык интерфейса ───────────────────────────────────────────────
  // Два языка: 'ru' (по умолчанию) и 'en'. Тексты карт берутся из
  // полей enTitle/enDesc в cards.js, интерфейс — из словаря UI_TEXT.
  //
  // Состояние живёт в URL (?lang=en), как ?proof=cmyk и #фильтр:
  // localStorage в проекте запрещён, а ссылкой на английскую версию
  // надо уметь делиться.
  var LANG = /[?&]lang=en\b/.test(location.search) ? 'en' : 'ru';

  var DEFAULT_CARD_FONT = 'salma';
  var CARD_FONTS = {
    salma: 'Salma Pro Med Narrow',
    'sofia-sans-extra-condensed': 'Sofia Sans Extra Condensed',
    'open-sans': 'Open Sans (75%)',
    'ubuntu-condensed': 'Ubuntu Condensed',
    cuprum: 'Cuprum',
    'news-cycle': 'News Cycle',
    arsenal: 'Arsenal',
    'fira-sans-condensed': 'Fira Sans Condensed',
    'pt-sans-narrow': 'PT Sans Narrow',
    'roboto-condensed': 'Roboto Condensed',
    'sofia-sans-condensed': 'Sofia Sans Condensed',
    'noto-sans': 'Noto Sans Condensed'
  };
  var VISIBLE_CARD_FONTS = [
    DEFAULT_CARD_FONT, 'sofia-sans-extra-condensed', 'open-sans', 'ubuntu-condensed', 'cuprum', 'news-cycle', 'arsenal'
  ];
  var DEFAULT_CARD_LABELS = 'italic';
  var CARD_LABEL_STYLES = {
    italic: 'cardLabelsItalic',
    regular: 'cardLabelsRegular',
    bold: 'cardLabelsBold',
    'caps-regular': 'cardLabelsCapsRegular',
    'caps-italic': 'cardLabelsCapsItalic',
    'caps-bold': 'cardLabelsCapsBold'
  };
  var cardViewParams = new URLSearchParams(location.search);
  var initialCardFont = cardViewParams.get('font');
  document.documentElement.dataset.cardFont = Object.hasOwn(CARD_FONTS, initialCardFont)
    ? initialCardFont : DEFAULT_CARD_FONT;
  var initialCardLabels = cardViewParams.get('labels');
  document.documentElement.dataset.cardLabels = Object.hasOwn(CARD_LABEL_STYLES, initialCardLabels)
    ? initialCardLabels : DEFAULT_CARD_LABELS;

  var UI_TEXT = {
    ru: {
      docTitle:      'Картотека карточек',
      h1:            'Ниндзя против Самураев',
      subtitle:      'Картотека',
      rulesLink:     '📖 Правила игры',
      rulesHref:     'rules/rules.html',
      cheatLink:     '📄 Памятка A5',
      cheatHref:     'rules/cheatsheet.html',
      reviewLink:    'Описания карт',
      reviewHref:    'mechanics/short_text_card_ideas.html',
      reviewCard:    'Выбрать текст ↗',
      cardFontLabel: 'Шрифт описаний',
      cardLabelsLabel: 'Стиль меток',
      cardLabelsRegular: 'Прямой · 11 пт',
      cardLabelsItalic: 'Курсив · 11 пт',
      cardLabelsBold: 'Жирный · 11 пт',
      cardLabelsCapsRegular: 'ПРОПИСНЫЕ · 11 пт',
      cardLabelsCapsItalic: 'ПРОПИСНЫЕ курсивом · 11 пт',
      cardLabelsCapsBold: 'ПРОПИСНЫЕ жирным · 11 пт',
      statTypes:     'типов карт',
      statTotal:     'карт в колоде',
      sidebarTitle:  'Статистика',
      playableTypes: 'Игровых типов',
      playableQty:   'Игровых карт',
      otherTypes:    'Неигровых типов',
      otherQty:      'Неигровых карт',
      trashTypes:    '🗑 Корзина (типов)',
      thGroup:       'Группа',
      thTypes:       'Типов',
      thQty:         'Карт',
      thPct:         '%',
      thTypesTitle:  'Количество типов карт',
      thQtyTitle:    'Количество карт в колоде',
      thPctTitle:    'Доля от общего количества карт',
      sectionLabel:  'Набор карт',
      all:           'Все',
      poison:        '☠ Яд',
      print:         '🖨 На печать',
      draft:         '✏ Черновик',
      trash:         '🗑 Корзина',
      rolectx:       '⚔ Клановые',
      hpctx:         '❤ Low/Full HP',
      charctx:       '👤 Именные',
      cardctx:       '▤ Другая карта',
      printQty:      ' Печать количеством (Quantity Based Print)',
      printBacks:    ' Печать рубашек',
      printBacksTip: 'После каждых 9 карточек добавляет страницу с рубашками для duplex-печати',
      cmyk:          ' 🎨 CMYK preview (Fogra39)',
      cmykTip:       'Превью с эмуляцией офсетной печати (Fogra39 ICC)',
      draftRow:      '✏ Черновик',
      ratioTitle:    'Оружие vs Защита',
      ratioText:     function (w, d, r) {
        return 'Оружие (' + w + ') / Защита (' + d + ') = ' + r + ' : 1';
      },
      countText:     function (types, qty, trash) {
        return types + ' видов · ' + qty + ' карт' +
               (trash > 0 ? ' · 🗑 ' + trash + ' в корзине' : '');
      },
      or:            'ИЛИ',
      tagPoison:     'Яд',
      tagPrint:      'На печать',
      tagDraft:      'Черновик',
      tagTrash:      'Корзина',
      artPending:    'Арт: на проверке',
      artOk:         'Арт: одобрен',
      artRedraw:     'Арт: на перерисовку',
      artLoading:    'Загрузка статуса…',
      artUnavailable: 'Статус арта недоступен',
      artSaving:     'Сохранение…',
      artSaveFailed: 'Не удалось сохранить',
      serverUp:      '● Сервер на связи',
      serverDown:    '● Сервер недоступен',
      serverDownTitle: 'Запустите: node server/server.js',
      langTitle:     'Interface language'
    },
    en: {
      docTitle:      'Card Catalogue',
      h1:            'Ninja vs Samurai',
      subtitle:      'Card Catalogue',
      rulesLink:     '📖 Game Rules',
      rulesHref:     'rules/rules-en.html',
      cheatLink:     '📄 Cheat Sheet A5',
      cheatHref:     'rules/cheatsheet-en.html',
      reviewLink:    'Card descriptions',
      reviewHref:    'mechanics/short_text_card_ideas.html?lang=en',
      reviewCard:    'Review text ↗',
      cardFontLabel: 'Card text font',
      cardLabelsLabel: 'Label style',
      cardLabelsRegular: 'Regular · 11 pt',
      cardLabelsItalic: 'Italic · 11 pt',
      cardLabelsBold: 'Bold · 11 pt',
      cardLabelsCapsRegular: 'UPPERCASE · 11 pt',
      cardLabelsCapsItalic: 'UPPERCASE italic · 11 pt',
      cardLabelsCapsBold: 'UPPERCASE bold · 11 pt',
      statTypes:     'card types',
      statTotal:     'cards in deck',
      sidebarTitle:  'Statistics',
      playableTypes: 'Playable types',
      playableQty:   'Playable cards',
      otherTypes:    'Non-playable types',
      otherQty:      'Non-playable cards',
      trashTypes:    '🗑 Trash (types)',
      thGroup:       'Group',
      thTypes:       'Types',
      thQty:         'Cards',
      thPct:         '%',
      thTypesTitle:  'Number of card types',
      thQtyTitle:    'Number of cards in the deck',
      thPctTitle:    'Share of the total card count',
      sectionLabel:  'Card Set',
      all:           'All',
      poison:        '☠ Poison',
      print:         '🖨 To print',
      draft:         '✏ Draft',
      trash:         '🗑 Trash',
      rolectx:       '⚔ Clan',
      hpctx:         '❤ Low/Full HP',
      charctx:       '👤 Named',
      cardctx:       '▤ Another card',
      printQty:      ' Quantity Based Print',
      printBacks:    ' Print card backs',
      printBacksTip: 'Adds a page of card backs after every 9 cards, for duplex printing',
      cmyk:          ' 🎨 CMYK preview (Fogra39)',
      cmykTip:       'Preview emulating offset print (Fogra39 ICC)',
      draftRow:      '✏ Draft',
      ratioTitle:    'Weapons vs Defense',
      ratioText:     function (w, d, r) {
        return 'Weapons (' + w + ') / Defense (' + d + ') = ' + r + ' : 1';
      },
      countText:     function (types, qty, trash) {
        return types + ' types · ' + qty + ' cards' +
               (trash > 0 ? ' · 🗑 ' + trash + ' in trash' : '');
      },
      or:            'OR',
      tagPoison:     'Poison',
      tagPrint:      'To print',
      tagDraft:      'Draft',
      tagTrash:      'Trash',
      artPending:    'Art: Pending',
      artOk:         'Art: Approved',
      artRedraw:     'Art: Needs redraw',
      artLoading:    'Loading status…',
      artUnavailable: 'Art status unavailable',
      artSaving:     'Saving…',
      artSaveFailed: 'Could not save',
      serverUp:      '● Server online',
      serverDown:    '● Server offline',
      serverDownTitle: 'Run: node server/server.js',
      langTitle:     'Язык интерфейса'
    }
  };

  // Строка из словаря по текущему языку.
  function t(key) {
    return UI_TEXT[LANG][key];
  }

  // Подпись типа карты: label / labelEn.
  function typeLabel(type) {
    var meta = TYPE_META[type];
    if (!meta) return type;
    return (LANG === 'en' && meta.labelEn) ? meta.labelEn : meta.label;
  }

  // Название группы-разделителя.
  function groupLabel(groupKey) {
    var dict = (LANG === 'en') ? GROUP_LABELS_EN : GROUP_LABELS;
    return dict[groupKey] || GROUP_LABELS[groupKey] || groupKey;
  }

  // Название, подзаголовок и описание карты. Если для en поля нет или оно
  // пустое, откатываемся на русское — карта без перевода всё равно читается.
  function cardTitle(card) {
    return (LANG === 'en' && card.enTitle) ? card.enTitle : card.title;
  }

  function cardSubtitle(card) {
    return (LANG === 'en' && card.enSubtitle) ? card.enSubtitle : card.subtitle;
  }

  function cardDesc(card) {
    if (LANG !== 'en') return card.desc;
    return (card.enDesc != null && card.enDesc !== '') ? card.enDesc : card.desc;
  }

  // ── Типографика ───────────────────────────────────────────────────

  // Экранирует HTML-спецсимволы в сыром тексте.
  function escapeHtml(text) {
    if (!text) return '';
    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  // Применяет &nbsp; после коротких слов (1–2 буквы) к уже готовому
  // HTML: обходит теги и обрабатывает каждый текстовый узел отдельно,
  // благодаря чему текст после <br> и внутри <span> тоже покрывается.
  function typographHtml(html) {
    if (!html) return '';
    return html.replace(/(<[^>]+>)|([^<]+)/g, function (match, tag, text) {
      if (text) {
        return text.replace(/(\s|^)([А-ЯЁа-яёA-Za-z]{1,2}) /g, '$1$2&nbsp;');
      }
      return match; // тег оставляем как есть
    });
  }

  // Оставляем typograph для обратной совместимости (используется вне renderDescPart).
  function typograph(text) {
    return typographHtml(escapeHtml(text));
  }

  // ── Построение блока описания карточки ───────────────────────────
  // Мягкие переносы по словарю работают и в браузерах без своих словарей.
  var DESC_HYPHENATORS = {};
  if (window.createHyphenator && window.hyphenationPatternsRu && window.hyphenationPatternsEnUs) {
    var hyphenOptions = { minWordLength: 7, html: true };
    DESC_HYPHENATORS.ru = window.createHyphenator(window.hyphenationPatternsRu, hyphenOptions);
    DESC_HYPHENATORS.en = window.createHyphenator(window.hyphenationPatternsEnUs, hyphenOptions);
  }

  // Если в desc встречается конструкция "-ИЛИ-" (с любыми пробелами
  // вокруг), описание разбивается на части, между которыми рисуется
  // компактный аналог .group-divider — горизонтальные линии и слово
  // «ИЛИ» по центру. CSS — в card.css.
  //
  // Дополнительно: каждая часть может начинаться с type-префикса
  // (UPPERCASE-русское слово, например ЛОВУШКА, ЗАЩИТА, МОДИФИКАТОР),
  // отделённого от остального текста ` | `. Префикс выделяется в
  // отдельный <span class="card-desc-prefix"> для стилизации (курсив).
  // Сам разделитель `|` в DOM не выводим — он только маркер в данных.
  //
  // Метки распознаются до мягких переносов, а &nbsp; вставляется
  // после обработки текста и разметки.
  function renderDescPart(text) {
    var m = /^([А-ЯЁ][А-ЯЁ\s]*?)\s*\|\s+/.exec(text);
    var html = applyLabels(escapeHtml(m ? text.slice(m[0].length) : text));
    if (m) {
      var prefix = escapeHtml(m[1].replace(/\s+/g, ' ').trim());
      html = '<span class="card-desc-prefix">' + prefix + '</span> ' + html;
    }
    var hyphenate = DESC_HYPHENATORS[LANG];
    if (hyphenate) {
      // Как и у переносов CSS, по краям слова оставляем хотя бы три буквы.
      html = hyphenate(html)
        .replace(/(^|[^\p{L}\u00AD])(\p{L}{1,2})\u00AD/gu, '$1$2')
        .replace(/\u00AD(?=\p{L}{1,2}(?![\p{L}\u00AD]))/gu, '');
    }
    return typographHtml(html);
  }

  // Заменяет {текст} в уже типографированной HTML-строке на
  // <span class="card-desc-label card-desc-label-<kind>">текст</span>.
  // Kind определяется по корневому маркеру в тексте (регистронезависимо).
  // У каждого вида — корни на обоих языках: подсветка бейджа должна
  // работать одинаково для «{На пороге вашей смерти}» и «{At death's door}».
  var DESC_LABEL_KINDS = [
    { kind: 'card',        roots: ['в паре с', 'paired with'] },
    { kind: 'samurai',     roots: ['самур', 'samurai'] },
    { kind: 'ninja',       roots: ['ниндз', 'ninja'] },
    // deathdoor проверяется РАНЬШЕ deathrattle: английское
    // «at death's door» содержит и 'door', и 'death', и должно
    // достаться порогу смерти, а не посмертному эффекту. В русском
    // та же коллизия: «{На пороге вашей смерти}» содержит и 'порог',
    // и 'смерт'.
    { kind: 'deathdoor',   roots: ['порог', "death's door"] },
    { kind: 'deathrattle', roots: ['смерт', 'death'] },
  ];

  // Пометка по имени персонажа: `{Така}`, `{Любимое оружие: Така}`,
  // `{Taka}`. Имя ищется целым словом, а не корнем: «така» иначе нашёлся
  // бы внутри «атака». Список — девять персонажей колоды на двух языках.
  var CHARACTER_NAME_RE = new RegExp(
    '(^|[^a-zа-яё])(усивака|таранага|сайго|хандзо|норио|иё|така|манасэ|минамото|' +
    'ushiwaka|taranaga|saigo|hanzo|norio|iyo|taka|manase|minamoto)(?![a-zа-яё])', 'i');

  function detectDescLabelKind(text) {
    var lower = text.toLowerCase();
    if (/^(выпад(?:ом)?|thrust)$/.test(lower.trim())) return 'thrust';
    if (CHARACTER_NAME_RE.test(lower)) return 'character';
    for (var i = 0; i < DESC_LABEL_KINDS.length; i++) {
      var roots = DESC_LABEL_KINDS[i].roots;
      for (var j = 0; j < roots.length; j++) {
        if (lower.indexOf(roots[j]) !== -1) {
          return DESC_LABEL_KINDS[i].kind;
        }
      }
    }
    return null;
  }

  function applyLabels(html) {
    return html
      .replace(/\[NL\]/g, '<br>')
      .replace(/\{([^}]+)\}/g, function (_, inner) {
        var kind = detectDescLabelKind(inner);
        var cls = 'card-desc-label' + (kind ? ' card-desc-label-' + kind : '');
        return '<span class="' + cls + '">' + inner + '</span>';
      });
  }

  // Разделитель веток описания: `-ИЛИ-` в русском тексте, `-OR-` в
  // английском. Регулярка понимает оба, чтобы одна и та же функция
  // работала с desc и enDesc.
  var OR_SPLIT_RE = /\s*-(?:ИЛИ|OR)-\s*/;

  function buildDescContent(desc) {
    var parts = String(desc).split(OR_SPLIT_RE)
      .map(function (p) { return p.replace(/^\s+|\s+$/g, ''); })
      .filter(function (p) { return p.length > 0; });

    if (parts.length <= 1) {
      return $('<div>', { class: 'card-desc' }).html(renderDescPart(desc));
    }

    var $wrap = $('<div>', { class: 'card-desc card-desc--split' });
    parts.forEach(function (part, i) {
      if (i > 0) {
        $wrap.append(
          $('<div>', { class: 'card-desc-or' }).append(
            $('<span>', { class: 'card-desc-or-line' }),
            $('<span>', { class: 'card-desc-or-label', text: t('or') }),
            $('<span>', { class: 'card-desc-or-line' })
          )
        );
      }
      $wrap.append(
        $('<div>', { class: 'card-desc-part' }).html(renderDescPart(part))
      );
    });
    return $wrap;
  }

  // Плашка принимает высоту текста. Подводим под неё фон и нижние иконки.
  function layoutCardArt(imgEl) {
    var card = imgEl.closest('.card');
    var wrap = card.querySelector('.card-desc-wrap');
    var cardHeight = card.offsetHeight;
    if (!wrap || !cardHeight) return;

    var descTop = wrap.offsetTop;
    var artHeight = imgEl.offsetHeight;
    var minArtHeight = Math.max(0, descTop - imgEl.offsetTop + 1);
    card.style.setProperty('--card-art-min-height', (minArtHeight / cardHeight * 100).toFixed(3) + '%');
    card.style.setProperty('--card-description-depth', ((cardHeight - descTop) / cardHeight * 100).toFixed(3) + '%');

    // У оптически выровненного оружия длинный текст поднимает центр арта.
    var artLift = artHeight ? Math.min(0, descTop - cardHeight * 0.82) / (2 * artHeight) * 100 : 0;
    card.style.setProperty('--art-label-offset', artLift.toFixed(3) + '%');
  }

  function layoutVisibleCardArt() {
    document.querySelectorAll('#grid .card-item:not(.card--hidden) .card-art').forEach(layoutCardArt);
  }

  var descLayoutFrame = 0;
  function scheduleDescLayout() {
    if (descLayoutFrame) return;
    descLayoutFrame = requestAnimationFrame(function () {
      descLayoutFrame = 0;
      layoutVisibleCardArt();
    });
  }

  function bindCardTextPicker(picker, dataKey, queryKey, defaultValue) {
    var settings = document.documentElement.dataset;
    picker.value = settings[dataKey];
    picker.disabled = false;
    picker.addEventListener('change', function () {
      var value = picker.value;
      settings[dataKey] = value;

      // Как и у RU/EN, настройка относится к текущей ссылке.
      var url = new URL(location.href);
      if (value === defaultValue) url.searchParams.delete(queryKey);
      else url.searchParams.set(queryKey, value);
      try { history.replaceState(null, '', url); }
      catch (e) { /* Некоторые браузеры ограничивают изменение URL у file://. */ }
      scheduleDescLayout();
    });
  }

  function buildCardTextPickers() {
    var fontPicker = document.getElementById('card-font');
    if (fontPicker) {
      fontPicker.replaceChildren();
      VISIBLE_CARD_FONTS.forEach(function (key) {
        fontPicker.add(new Option(CARD_FONTS[key], key));
      });
      // Прежние ссылки открываются с выбранным в них шрифтом.
      var currentFont = document.documentElement.dataset.cardFont;
      if (!VISIBLE_CARD_FONTS.includes(currentFont)) {
        var oldOption = new Option(CARD_FONTS[currentFont], currentFont);
        oldOption.hidden = true;
        fontPicker.add(oldOption);
      }
      bindCardTextPicker(fontPicker, 'cardFont', 'font', DEFAULT_CARD_FONT);
    }

    var labelsPicker = document.getElementById('card-labels');
    if (labelsPicker) {
      labelsPicker.replaceChildren();
      Object.entries(CARD_LABEL_STYLES).forEach(function ([key, translation]) {
        var option = new Option(t(translation), key);
        option.dataset.i18n = translation;
        labelsPicker.add(option);
      });
      bindCardTextPicker(labelsPicker, 'cardLabels', 'labels', DEFAULT_CARD_LABELS);
    }
  }

  // ── Построение тегов типов на карточке ───────────────────────────
  function buildTypeTags(types, tags) {
    var $wrap = $('<div>', { class: 'card-types' });
    $.each(types, function (_, type) {
      var meta = TYPE_META[type] || { color: '#555' };
      $('<span>', {
        class: 'type-tag',
        text: typeLabel(type),
        css: { '--tag-color': meta.color }
      }).appendTo($wrap);
    });
    if (tags.indexOf('poison') !== -1) {
      $('<span>', { class: 'type-tag type-tag--poison', text: t('tagPoison') }).appendTo($wrap);
    }
    if (tags.indexOf('toPrint') !== -1) {
      $('<span>', { class: 'type-tag type-tag--print', text: t('tagPrint') }).appendTo($wrap);
    }
    if (tags.indexOf('draft') !== -1) {
      $('<span>', { class: 'type-tag type-tag--draft', text: t('tagDraft') }).appendTo($wrap);
    }
    if (tags.indexOf('trash') !== -1) {
      $('<span>', { class: 'type-tag type-tag--trash', text: t('tagTrash') }).appendTo($wrap);
    }
    return $wrap;
  }

  // ── Жёлтая плашка описания ────────────────────────────────────────
  // Вынесена из buildCard отдельной функцией: при переключении языка
  // содержимое плашки пересобирается на месте, без перестройки всей
  // карточки (см. applyLanguage).
  // ── Варианты рамки и разделителя ──────────────────────────────────
  // Маска и разделитель нарисованы в нескольких экземплярах с ОДНИМИ И
  // ТЕМИ ЖЕ параметрами, но разным зерном шума: характер штриха,
  // толщина, геометрия и тон совпадают, а конкретные зубцы отличаются.
  // Экземпляр выбирается по остатку от деления id карты — выбор
  // детерминированный, у карты всегда одна и та же рамка, но на
  // печатном листе 3×3 соседи перестают повторять друг друга пиксель
  // в пиксель. Файлы: media/mask_0..3.png, media/delimiter_0..2.png.
  var MASK_VARIANTS  = 4;
  var DELIM_VARIANTS = 3;

  // Группы без значка типа: у ролей и персонажей тип карты ничего не
  // говорит игроку — это не игровые карты (ср. NON_PLAYABLE_GROUPS).
  var NO_GROUP_ICON = ['character', 'role'];

  function maskSrc(card) {
    return 'media/mask_' + ((card.id || 0) % MASK_VARIANTS) + '.png';
  }

  function delimiterSrc(card) {
    return 'media/delimiter_' + ((card.id || 0) % DELIM_VARIANTS) + '.png';
  }

  // ── Значок стопки ──────────────────────────────────────────────────
  // Бейдж с белым рваным ободком используется в трёх случаях:
  //   1) в icons[] стоит ИМЯ ГРУППЫ: «Шипастый щит» несёт "defense",
  //      «Макибиши» — "trap", «Блок» — "intervention". Это второй тип
  //      карты; цвет и силуэт берутся у группы.
  //   2) пометка из STACK_BADGE: свой цвет и свой силуэт.
  //   3) пометка из STACK_BADGE с png: прежний рисунок целиком — инь-ян,
  //      сердце, жетоны — уменьшен и вложен в ту же врезку. Ни заливки,
  //      ни перекраски: графика остаётся как была, меняется только рамка.
  var STACK_BADGE = {
    poison:  { color: '#4F7A21', glyph: 'media/icons/poison.svg' },
    // Выпад — раны мимо механики атаки: не блокируется защитой, не будит
    // ловушку, не тратит попытку атаки. Вспомогательная пометка, не тип;
    // в плашке описания дублируется подписью (см. buildDescWrap).
    thrust:  { color: '#8B1E2D', glyph: 'media/icons/thrust.svg' },
    // raw: цветного слоя нет, середина остаётся белой, а цвет несёт сам
    // рисунок — сердце красное, тайцзи красно-синее, монеты чёрные.
    rolectx: { glyph: 'media/icons/rolectx.svg', raw: true },
    hpctx:   { glyph: 'media/icons/hpctx.svg',   raw: true },
    // Безликий бюст с прежней рубашки персонажей — условие по имени:
    // `{Така}`, `{Любимое оружие: Норио}`. Цвет — тушь, как у типов.
    charctx: { glyph: 'media/icons/charctx.svg', raw: true },
    // Условие по другой игровой карте; две карты без стрелки добора.
    cardctx: { glyph: 'media/icons/cardctx.svg', raw: true },
    charges: { glyph: 'media/icons/charges.svg', raw: true },
    hp:      { png: 'media/hp.png' }
  };

  // Пометки-свойства, которые кроме бейджа в стопке подписываются в
  // плашке описания, перед текстом.
  var MARK_LABELS = {
    thrust:  { ru: 'Выпад',  en: 'Thrust' }
  };

  // Старые имена пометок, которые на деле означают группу карт.
  // "effect8" значит, что карта уходит эффектом на другого игрока.
  // Восьмёрка на старом циферблате была про
  // «бесконечный» эффект и только путала; рисуем бейдж группы «Эффекты».
  var STACK_ALIAS = {
    effect8: 'effect'
  };

  function stackBadge(icon) {
    icon = STACK_ALIAS[icon] || icon;
    if (STACK_BADGE[icon]) return STACK_BADGE[icon];
    if (GROUP_TITLE_COLOR[icon]) {
      return { color: GROUP_TITLE_COLOR[icon],
               glyph: 'media/types/' + icon + '.svg' };
    }
    return null;
  }

  function buildStackIcon(icon) {
    // Раны — не бейдж, а голая метка на арте: красный порез с белой
    // цифрой, цвет запечён в SVG. Кружок тут лишний — пометка стоит на
    // каждой боевой карте и в кружке спорила бы с артом.
    // Сложность атаки — тоже голая метка: крест наручей как подложка
    // (сколько рук нужно на блок) и цифра Han Zi в тёмном кружке поверх.
    // complexity_any подписан звездой. Файлы — media/icons/complexity*.svg.
    // У метательного оружия вместо сложности стоит сюрикен.
    if (icon === 'ranged' || /^dmg\d$/.test(icon) || /^complexity/.test(icon)) {
      return $('<img>', {
        class: 'card-icon card-icon-mark card-icon-' + icon,
        src: 'media/icons/' + icon + '.svg',
        alt: icon,
        draggable: false
      });
    }
    var badge = stackBadge(icon);
    if (!badge) {
      return $('<img>', {
        class: 'card-icon card-icon-' + icon,
        src: 'media/' + icon + '.png',
        alt: icon,
        draggable: false
      });
    }
    // Четыре слоя снизу вверх: белая подложка с рваной кромкой (PNG,
    // одна на все бейджи), ровный круг цвета (CSS), тень врезки (PNG),
    // силуэт (SVG).
    var $badge = $('<span>', { class: 'card-icon card-icon-type card-icon-' + icon });
    $badge.append($('<img>', {
      class: 'card-icon-type-base',
      src: 'media/icon_badge_inset.png',
      alt: '',
      draggable: false
    }));
    if (badge.png) {
      // прежний рисунок как есть, только уменьшен внутрь белого ободка
      $badge.append($('<img>', {
        class: 'card-icon-type-pic',
        src: badge.png,
        alt: icon,
        draggable: false
      }));
    } else if (badge.color) {
      $badge.append($('<span>', { class: 'card-icon-type-fill' }).css('background', badge.color));
    }
    // Тень врезки — поверх заливки или рисунка, иначе она легла бы
    // только на белый ободок, а середина осталась плоской.
    $badge.append($('<img>', {
      class: 'card-icon-type-shade',
      src: 'media/icon_badge_shade.png',
      alt: '',
      draggable: false
    }));
    if (badge.glyph) {
      $badge.append($('<img>', {
        class: 'card-icon-type-glyph' + (badge.raw ? ' card-icon-type-glyph--raw' : ''),
        src: badge.glyph,
        alt: icon,
        draggable: false
      }).on('error', function () { $(this).closest('.card-icon').hide(); }));
    }
    return $badge;
  }

  function buildDescWrap(card) {
    var desc = cardDesc(card);
    if (!desc) return null;

    var blockLabels = card.types
      .filter(function (type) { return BLOCK_TYPES.indexOf(type) !== -1; })
      .map(typeLabel);

    var $descContent = buildDescContent(desc);

    // Подписи вроде «выпад» рядом с типами — выводятся из пометок в
    // icons[], чтобы текст и бейдж не могли разойтись. Это свойства, а
    // не типы, поэтому отдельный span своим цветом (цвет бейджа).
    var marks = (card.icons || []).filter(function (icon) {
      // В условной ветке метка может стоять у самого эффекта.
      return MARK_LABELS[icon] && !$descContent.find('.card-desc-label-' + icon).length;
    });

    if (blockLabels.length || marks.length) {
      var $target = $descContent.hasClass('card-desc--split')
        ? $descContent.find('.card-desc-part').first()
        : $descContent;
      // Пробел после точки позволяет переносить соседние метки и начало описания.
      // prepend ставит в начало, поэтому идём с конца — порядок как в icons[]
      marks.slice().reverse().forEach(function (icon) {
        $target.prepend($('<span>', {
          class: 'card-block-' + icon,
          text: MARK_LABELS[icon][LANG === 'en' ? 'en' : 'ru'] + '\u00A0· '
        }));
      });
      if (blockLabels.length) {
        $target.prepend($('<span>', {
          class: 'card-block-types',
          // Перед точкой-разделителем NBSP: точка не отрывается от слова
          // и не уезжает одна на новую строку (Вмешательство · Модификатор).
          text: blockLabels.join('\u00A0· ') + '\u00A0· '
        }));
      }
    }

    return $('<div>', { class: 'card-desc-wrap', lang: LANG }).append(
      $('<img>', { class: 'card-delimiter', src: delimiterSrc(card), alt: '', draggable: false }),
      $descContent
    );
  }

  // ── Проверка арта ─────────────────────────────────────────────────
  var ART_LABEL_KEYS = {
    [ART_STATUS.PENDING]: 'artPending',
    [ART_STATUS.OK]: 'artOk',
    [ART_STATUS.REQUIRES_REDRAW]: 'artRedraw'
  };
  var artLoadMessage = 'artLoading';
  var artSaveMessages = new Map();

  function syncArtReview($items, card) {
    var label = ART_LABEL_KEYS[card.art];
    var message = artLoadMessage || artSaveMessages.get(card.id);
    var busy = !!artLoadMessage || message === 'artSaving';

    $items.attr('data-art-status', card.art);
    $items.find('.card-art-status').attr('data-i18n', label).text(t(label));
    $items.find('.card-art-feedback')
      .attr('data-i18n', message || null)
      .text(message ? t(message) : '');
    $items.find('.card-art-action').each(function () {
      $(this).attr({
        'aria-pressed': String(this.value === card.art),
        'aria-disabled': String(busy)
      });
    });
  }

  var API_BASE = window.API_BASE || 'http://localhost:8787';

  // ── Состояние локального сервера (/health) ────────────────────────
  var serverUp = null; // null = ещё не проверяли
  function renderServerStatus() {
    var $s = $('#server-status');
    if (serverUp === null) return;
    $s.attr('data-state', serverUp ? 'up' : 'down')
      .text(t(serverUp ? 'serverUp' : 'serverDown'))
      .attr('title', serverUp ? API_BASE : t('serverDownTitle'));
  }
  async function checkHealth() {
    var was = serverUp;
    try {
      var r = await fetch(API_BASE + '/health', { cache: 'no-store' });
      serverUp = r.ok && (await r.json()).ok === true;
    } catch (e) {
      serverUp = false;
    }
    renderServerStatus();
    return was !== serverUp;
  }

  async function loadArtStatuses() {
    try {
      var r = await fetch(API_BASE + '/api/art-status', { cache: 'no-store' });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      var data = await r.json();
      Object.keys(data).forEach(function (id) {
        if (Object.hasOwn(CARD_BY_ID, id) && Object.hasOwn(ART_LABEL_KEYS, data[id])) {
          CARD_BY_ID[id].art = data[id];
        }
      });
      artLoadMessage = null;
    } catch (err) {
      artLoadMessage = 'artUnavailable';
      console.warn('[art] Не удалось загрузить статусы:', err.message);
    }

    $grid.find('.card-item[data-card-id]').each(function () {
      var $item = $(this);
      syncArtReview($item, CARD_BY_ID[$item.attr('data-card-id')]);
    });
  }

  async function saveArtStatus(card, status) {
    if (artLoadMessage || artSaveMessages.get(card.id) === 'artSaving' || card.art === status) return;
    var $items = $grid.find('.card-item[data-card-id="' + card.id + '"]');
    artSaveMessages.set(card.id, 'artSaving');
    syncArtReview($items, card);
    try {
      var r = await fetch(API_BASE + '/api/art-status/' + encodeURIComponent(card.id), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: status })
      });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      card.art = status;
      artSaveMessages.delete(card.id);
    } catch (err) {
      artSaveMessages.set(card.id, 'artSaveFailed');
      console.warn('[art] Не удалось сохранить статус карты ' + card.id + ':', err.message);
    } finally {
      syncArtReview($items, card);
    }
  }

  function positionArtReview(item) {
    var panel = item.querySelector('.card-art-review');
    if (!panel) return;
    var footer = panel.parentElement;
    if (!footer.offsetWidth) return;
    var bounds = footer.getBoundingClientRect();
    var scale = bounds.width / footer.offsetWidth;
    var viewportWidth = document.documentElement.clientWidth;
    panel.style.setProperty('--art-review-max-width', (viewportWidth - 16) / scale + 'px');
    var panelWidth = panel.offsetWidth * scale;
    var requiredSpace = panelWidth + 8 * scale + 8;
    var fitsLeft = bounds.left >= requiredSpace;
    var fitsRight = viewportWidth - bounds.right >= requiredSpace;
    panel.classList.toggle('card-art-review--right', !fitsLeft && fitsRight);
    panel.classList.toggle('card-art-review--below', !fitsLeft && !fitsRight);
    var right = Math.min(Math.max(bounds.right, panelWidth + 8), viewportWidth - 8);
    panel.style.setProperty('--art-review-offset', (bounds.right - right) / scale + 'px');
  }

  function buildArtReview(cardId) {
    var card = CARD_BY_ID[cardId];
    var textLink = card.desc && !(card.tags || []).includes('trash') ? $('<a>', {
      class: 'card-description-link', target: '_blank', rel: 'noopener',
      'data-i18n': 'reviewCard', 'data-review-id': cardId
    }) : null;
    return $('<div>', { class: 'card-art-review' }).append(
      $('<span>', { class: 'card-art-status' }),
      $('<button>', {
        class: 'card-art-action', type: 'button', value: ART_STATUS.OK, text: 'OK'
      }),
      $('<button>', {
        class: 'card-art-action', type: 'button', value: ART_STATUS.REQUIRES_REDRAW, text: 'REDRAW'
      }),
      $('<span>', { class: 'card-art-feedback', role: 'status' }),
      textLink
    ).on('click', '.card-art-action', function (e) {
      e.stopPropagation();
      saveArtStatus(CARD_BY_ID[cardId], this.value);
    }).on('click mousedown', function (e) {
      e.stopPropagation();
    });
  }

  // ── Построение карточки ───────────────────────────────────────────
  function buildCardFace(card) {
    // Фон плашки заголовка. Тот же цвет идёт в заливку кружка типа —
    // один в один. У персонажей здесь null: плашке и кружку бумажный
    // фон задаёт CSS (.card-character .card-title-wrap / -group-fill).
    var titleBg = card.titleBgColor
               || (card.group === 'character'
                     ? null
                     : (GROUP_TITLE_COLOR[card.group] || '#2E2A28'));

    // Роли рисуются иначе: тушевая фигура одним цветом на белом, без
    // маски-рамки и без плашки — название стоит прямо на белом поле
    // арта, тем же цветом, что фигура (titleBgColor карты). Арт у ролей
    // сразу в пропорции карты (611:978) и занимает её целиком.
    var isRole = card.group === 'role';

    // Внутренний блок арта — маска + заголовок + описание
    return $('<div>', { class: 'card' }).append(

      // Слой 0: фон группы (только для weapon)
      card.group === 'weapon'
        ? $('<img>', { class: 'card-bg', src: card.tags.indexOf('poison') !== -1 ? 'media/weapon_bg_poisoned.png' : 'media/weapon_bg.png', alt: '', draggable: false })
        : null,

      // Слой 0.5: overlay-фон для оружия с iconsOr — поверх weapon_bg,
      // но под card-art. Сигналит, что у оружия есть альтернативная
      // ветка использования (см. конструкцию "-ИЛИ-" в desc).
      // Если файла media/weapon_bg_or.png нет — img молча прячется.
      (card.group === 'weapon' && card.iconsOr && card.iconsOr.length)
        ? $('<img>', {
            class: 'card-bg-or',
            src: 'media/weapon_bg_or.png',
            alt: '',
            draggable: false
          }).on('error', function () { $(this).hide(); })
        : null,

      // Слой 1: арт (самый нижний).
      $('<img>', { class: 'card-art', src: card.img, alt: card.title, loading: 'lazy' })
        .on('load', function () {
          layoutCardArt(this);
        }),

      // Слой 2: иконки из icons[] — вертикальный стек в левом верхнем углу арта
      card.icons && card.icons.length
        ? $('<div>', { class: 'card-icons' }).append(
            $.map(card.icons, function (icon) {
              return buildStackIcon(icon);
            })
          )
        : null,

      // Слой 2b: иконки из iconsOr[] — зеркало icons по углу.
      // Вертикальный стек заякорен в правом нижнем углу карты:
      // ПОСЛЕДНИЙ элемент массива стоит в углу, первый — вверху стопки
      // (порядок в массиве не переворачиваем). Обычно используется
      // парно с конструкцией "-ИЛИ-" в desc: первая ветка описания
      // обозначается icons, альтернатива — iconsOr.
      card.iconsOr && card.iconsOr.length
        ? $('<div>', { class: 'card-icons-or' }).append(
            $.map(card.iconsOr, function (icon) {
              return buildStackIcon(icon);
            })
          )
        : null,

      // Слой 3: маска/рамка поверх арта (у ролей рамки нет)
      isRole ? null :
      $('<img>', { class: 'card-mask', src: maskSrc(card), alt: '', draggable: false }),

      // Слой 3: заголовок в верхней полосе маски
      // Приоритет фона:
      //   1. card.titleBgColor (per-card override) — самый высокий
      //   2. для group=character ничего inline не ставим — паперовый
      //      фон задаёт CSS-правило .card-character .card-title-wrap
      //   3. иначе GROUP_TITLE_COLOR[group] || '#2E2A28'
      (function () {
        var $tw = $('<div>', { class: 'card-title-wrap' });
        if (isRole) $tw.css('color', titleBg);          // роли: цвет букв, фона нет
        else if (titleBg) $tw.css('background', titleBg);
        $tw.append(
          $('<span>', { class: 'card-title', text: cardTitle(card) }),
          card.subtitle
            ? $('<span>', { class: 'card-subtitle', text: cardSubtitle(card) })
            : null
        );
        return $tw;
      })(),

      // Слой HP: иконка сердца с числом — только для персонажей
      card.hp != null
        ? $('<div>', { class: 'card-hp' }).append(
            $('<img>', { class: 'card-hp-img', src: 'media/hp.png', alt: '', draggable: false }),
            $('<span>', { class: 'card-hp-value', text: card.hp })
          )
        : null,

      // Слой 5: значок типа — арка поверх маски, по центру низа плашки.
      // Персонажам и ролям не рисуется: это не игровые карты, тип у них
      // ничего не сообщает (см. NON_PLAYABLE_GROUPS).
      NO_GROUP_ICON.indexOf(card.group) !== -1 ? null :
      $('<span>', { class: 'card-group-icon' }).append(
        // Заливка кружка повторяет фон плашки заголовка один в один.
        // Силуэт поверх неё белый — как и текст названия на той же плашке.
        (function () {
          var $fill = $('<span>', { class: 'card-group-fill' });
          if (titleBg) $fill.css('background', titleBg);
          return $fill;
        })(),
        $('<img>', {
          class: 'card-group-disc',
          src: 'media/type_disc.png',
          alt: '',
          draggable: false
        }),
        $('<img>', {
          class: 'card-group-glyph',
          src: 'media/types/' + card.group + '.svg',
          alt: '',
          draggable: false
        }).on('error', function () {
          // Прячем кружок целиком, а не только силуэт: пустая белая
          // нашлёпка выглядела бы поломкой, а не «нет иконки».
          $(this).closest('.card-group-icon').hide();
        })
      ),

      // Слой 4: жёлтая плашка с описанием внизу (только если есть текст)
      buildDescWrap(card)
    );
  }

  function cardItemAttributes(card) {
    var typeClasses = $.map(card.types, function (type) { return 'type-' + type; }).join(' ');
    return {
      class: 'card-item ' + typeClasses +
             (card.group === 'character' ? ' card-character' : '') +
             (card.group === 'role' ? ' card-role' : ''),
      'data-card-id': card.id,
      'data-types': card.types.join(' '),
      'data-group': card.group || 'action',
      'data-qty': card.qty || 1,
      'data-tags': (card.tags || []).join(' '),
      'data-icons': (card.icons || []).join(' '),
      'data-has-todo': ((card.desc || '').toLowerCase().indexOf('todo') !== -1 ||
                        (card.img  || '').indexOf('card_todo.png') !== -1) ? '1' : null
    };
  }

  // На странице сравнения рендерим только лицевую сторону карты.
  if (document.body.classList.contains('description-review')) {
    window.CardPreview = {
      build: function (card, lang) {
        LANG = lang === 'en' ? 'en' : 'ru';
        return $('<div>', cardItemAttributes(card)).append(buildCardFace(card))[0];
      },
      buildDescription: function (card, lang) {
        LANG = lang === 'en' ? 'en' : 'ru';
        return $('<div>', cardItemAttributes(card)).append(
          $('<div>', { class: 'card' }).append(buildDescWrap(card))
        )[0];
      },
      layout: function (root) {
        root.querySelectorAll('.card-art').forEach(layoutCardArt);
      }
    };
    return;
  }

  function buildCard(card) {

    // Кнопка «поделиться» — видна только когда карта в зуме (CSS),
    // ставит location.hash = card-<ID> и копирует полный URL в буфер.
    // По этому хешу страница автоматически зумирует карту при загрузке
    // (см. zoomCardById ниже). Кладём её в .card-footer перед местом,
    // после qty.
    var $shareBtn = $('<button>', {
      type: 'button',
      class: 'card-share-btn',
      title: 'Скопировать ссылку на карту',
      html: '\u{1F517}'  // 🔗
    }).on('click', function (e) {
      e.stopPropagation();
      e.preventDefault();
      var hash = 'card-' + card.id;
      // Embed-URL — для вставки в iframe: показывает только эту карту
      // на белом фоне. Обычный hash-URL обновляем для навигации внутри
      // приложения (зум при перезагрузке), но в буфер кладём embed.
      var embedUrl = new URL(location.href);
      embedUrl.search = '';
      embedUrl.hash = '';
      embedUrl.searchParams.set('embed', card.id);
      if (LANG === 'en') embedUrl.searchParams.set('lang', 'en');
      var font = document.documentElement.dataset.cardFont;
      if (font !== DEFAULT_CARD_FONT) embedUrl.searchParams.set('font', font);
      var labelStyle = document.documentElement.dataset.cardLabels;
      if (labelStyle !== DEFAULT_CARD_LABELS) embedUrl.searchParams.set('labels', labelStyle);
      if (location.hash !== '#' + hash) {
        location.hash = hash;
      }

      var $btn = $(this);
      var orig = $btn.html();
      function flash(sym, modCls) {
        $btn.html(sym)
            .removeClass('card-share-btn--ok card-share-btn--err')
            .addClass(modCls);
        setTimeout(function () {
          $btn.html(orig).removeClass('card-share-btn--ok card-share-btn--err');
        }, 1500);
      }

      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(embedUrl.href).then(
          function () { flash('✓', 'card-share-btn--ok'); },
          function () { flash('✗', 'card-share-btn--err'); }
        );
      } else {
        // Fallback для контекстов без Clipboard API (file://, старые браузеры)
        window.prompt('Скопируйте ссылку:', embedUrl.href);
      }
    }).on('mousedown', function (e) { e.stopPropagation(); });

    // Внешний контейнер: card + footer (типы слева, qty + share справа).
    var $footer = $('<div>', { class: 'card-footer' }).append(
      buildTypeTags(card.types, card.tags || []),
      $('<div>', { class: 'card-qty', text: '×' + (card.qty || 1) }),
      $shareBtn,
      EMBED_ID ? null : buildArtReview(card.id)
    );

    var $item = $('<div>', cardItemAttributes(card)).append(buildCardFace(card), $footer);

    if (!EMBED_ID) syncArtReview($item, card);

    $item.on('click', function (e) {
      var $this = $(this);
      var isOpen = $this.hasClass('is-zoomed');

      // Закрыть все остальные
      $('.card-item.is-zoomed').not($this).removeClass('is-zoomed');

      // Переключить текущую
      $this.toggleClass('is-zoomed', !isOpen);

      // Клик вне карточки — закрыть
      if (!isOpen) {
        e.stopPropagation();
      }
    });

    return $item;
  }

  // ── Разделитель группы ────────────────────────────────────────────
  function buildGroupDivider(groupKey) {
    var label = groupLabel(groupKey);
    var color = (TYPE_META[groupKey] || {}).color || '#7a5a2a';
    return $('<div>', {
      class: 'group-divider',
      'data-group-divider': groupKey,
      css: { '--group-color': color }
    }).append(
      $('<div>', { class: 'group-divider-line' }),
      $('<span>', { class: 'group-divider-label', text: label }),
      $('<div>', { class: 'group-divider-line' })
    );
  }

  // ── Рендер: всё в $grid с разделителями ──────────────────────────
  var $grid = $('#grid');

  $grid.on('mouseenter focusin transitionend', '.card-item', function () {
    positionArtReview(this);
  });
  $(window).on('resize', function () {
    $grid.find('.card-item:hover, .card-item:focus-within, .card-item.is-zoomed').each(function () {
      positionArtReview(this);
    });
    scheduleDescLayout();
  });

  // Индекс карт по id — для переключения языка. Через jQuery .data()
  // это не сделать: qty-клоны создаются через .clone(false) и данные
  // не наследуют, а data-card-id у них есть. id уникален по колоде.
  var CARD_BY_ID = {};
  $.each(CARDS, function (_, card) { CARD_BY_ID[String(card.id)] = card; });

  // Группируем все карты по group (включая trash — они нужны в обоих местах)
  var grouped = {};
  $.each(CARDS, function (_, card) {
    var g = card.group || 'action';
    if (!grouped[g]) grouped[g] = [];
    grouped[g].push(card);
  });

  // В embed-режиме (?embed=<ID>) строим ровно одну карту вместо всей колоды.
  // Иначе каждый iframe тянет арт всех 190 карт, и страница идей с
  // несколькими десятками превью упирается в ERR_INSUFFICIENT_RESOURCES.
  var EMBED_ID = (new URLSearchParams(window.location.search)).get('embed');

  // Рендерим группу за группой.
  // Trash-карты попадают сюда тоже, но помечаются data-trash-real="1"
  // и по умолчанию скрыты — показываются только при активном __trash__ фильтре.
  $.each(GROUP_ORDER, function (_, groupKey) {
    var cards = grouped[groupKey];
    if (!cards || cards.length === 0) return;

    $grid.append(buildGroupDivider(groupKey));

    $.each(cards, function (_, card) {
      if (EMBED_ID && String(card.id) !== String(EMBED_ID)) return;

      var $item = buildCard(card);
      var isTrash = (card.tags || []).indexOf('trash') !== -1;
      if (isTrash) {
        $item.attr('data-trash-real', '1').addClass('card--hidden');
      }
      $grid.append($item);

      // Клоны для режима «Печать количеством»: qty-1 копий, всегда скрыты на экране.
      if (!isTrash && !EMBED_ID) {
        var qty = card.qty || 1;
        for (var q = 1; q < qty; q++) {
          $grid.append(
            $item.clone(false)
              .addClass('card-print-clone card--hidden')
              .removeAttr('id')
          );
        }
      }
    });
  });

  // Псевдо-группа «Демо» — копии персонажей с арт-подменой из DEMO_ART,
  // помечены data-demo-pseudo="1". Видны только в режиме «Все», в счётчик
  // и в печать не идут.
  var demoCards = CARDS.filter(function (card) {
    return card.group === 'character' && DEMO_ART[card.id] &&
      DEMO_ART[card.id] !== card.img && (card.tags || []).indexOf('trash') === -1;
  });
  if (demoCards.length > 0 && !EMBED_ID) {
    $grid.append(buildGroupDivider('demo'));
    $.each(demoCards, function (_, card) {
      var demoCard = $.extend({}, card, { img: DEMO_ART[card.id] });
      $grid.append(buildCard(demoCard).attr('data-demo-pseudo', '1'));
    });
  }

  // Псевдо-группа «Корзина» — те же trash-карты, помечены data-trash-pseudo="1"
  // По умолчанию видимы; скрываются при активном __trash__ фильтре.
  var trashCards = CARDS.filter(function (card) {
    return (card.tags || []).indexOf('trash') !== -1;
  });
  if (trashCards.length > 0 && !EMBED_ID) {
    $grid.append(buildGroupDivider('trash'));
    $.each(trashCards, function (_, card) {
      $grid.append(buildCard(card).attr('data-trash-pseudo', '1'));
    });
  }

  // ── Фильтрация ────────────────────────────────────────────────────
  function applyFilter() {
    var totalTypes = 0;
    var totalQty = 0;
    var trashTypes = 0;
    var visibleByGroup = {};
    var isTrashMode = activeMode === '__trash__';

    $('#grid .card-item').each(function () {
      var $el       = $(this);
      if ($el.hasClass('card-print-clone')) return; // клоны управляются отдельно
      var isReal    = !!$el.attr('data-trash-real');
      var isPseudo  = !!$el.attr('data-trash-pseudo');
      var isDemo    = !!$el.attr('data-demo-pseudo');
      var cardTypes = $el.data('types').split(' ');
      var cardTags  = ($el.data('tags')  || '').toString().split(' ');
      var cardIcons = ($el.data('icons') || '').toString().split(' ');

      var visible;

      if (isDemo) {
        // Демо-копии персонажей: только в режиме «Все», как Корзина.
        visible = !activeMode;

      } else if (isPseudo) {
        // Pseudo-копии в Корзине: видны только в режиме «Все» — под любым
        // фильтром (черновики, печать, тип…) корзина не показывается вовсе,
        // а в __trash__ режиме их заменяют real-копии в родных группах.
        visible = !activeMode;

      } else if (isReal) {
        // Real-копии в родных группах: видны только когда активен __trash__ фильтр
        visible = isTrashMode;

      } else {
        // Обычные карты (не trash): стандартная логика фильтрации
        if (isTrashMode) {
          visible = false;
        } else if (activeMode === '__poison__') {
          visible = cardTags.indexOf('poison') !== -1;
        } else if (activeMode === '__print__') {
          visible = cardTags.indexOf('toPrint') !== -1;
        } else if (activeMode === '__draft__') {
          visible = cardTags.indexOf('draft') !== -1 ||
                    $el.attr('data-has-todo') === '1';
        } else if (activeMode === '__rolectx__') {
          visible = cardIcons.indexOf('rolectx') !== -1;
        } else if (activeMode === '__hpctx__') {
          visible = cardIcons.indexOf('hpctx') !== -1;
        } else if (activeMode === '__charctx__') {
          visible = cardIcons.indexOf('charctx') !== -1;
        } else if (activeMode === '__cardctx__') {
          visible = cardIcons.indexOf('cardctx') !== -1;
        } else if (activeMode) {
          visible = cardTypes.indexOf(activeMode) !== -1;
        } else {
          visible = true;
        }
      }

      $el.toggleClass('card--hidden', !visible);
      if (visible) {
        if (isPseudo) {
          trashTypes++;
        } else if (!isDemo) {
          totalTypes++;
          totalQty += parseInt($el.data('qty'), 10) || 1;
        }
        var g = isDemo ? 'demo' : isPseudo ? 'trash' : $el.data('group');
        visibleByGroup[g] = (visibleByGroup[g] || 0) + 1;
      }
    });

    // Показываем разделитель только если в группе есть видимые карточки
    $('[data-group-divider]').each(function () {
      var g = $(this).data('group-divider');
      $(this).toggleClass('group-divider--hidden', !visibleByGroup[g]);
    });

    // Переупорядочиваем группы: при активном type-фильтре группа,
    // соответствующая фильтру, идёт первой
    var isTypeFilter = activeMode && activeMode.indexOf('__') !== 0;
    $('[data-group-divider]').each(function () {
      $(this).css('order', '');
    });
    $('#grid .card-item').each(function () {
      $(this).css('order', '');
    });
    if (isTypeFilter) {
      $('[data-group-divider]').each(function () {
        var g = $(this).data('group-divider');
        $(this).css('order', g === activeMode ? -2 : '');
      });
      $('#grid .card-item').each(function () {
        var $el = $(this);
        var g = $el.attr('data-demo-pseudo') ? 'demo'
              : $el.attr('data-trash-pseudo') ? 'trash' : $el.data('group');
        $el.css('order', g === activeMode ? -1 : '');
      });
    }

    $('.count').text(t('countText')(totalTypes, totalQty,
                                    isTrashMode ? 0 : trashTypes));

    // Подсветка активных кнопок
    $('.filter-btn').each(function () {
      var t = $(this).data('type');
      if (t === '__all__') {
        $(this).toggleClass('active', activeMode === null);
      } else {
        $(this).toggleClass('active', activeMode === t);
      }
    });
    scheduleDescLayout();
  }

  // ── Вспомогательная: установить фильтр и записать в hash ─────────
  var VALID_MODES = ALL_TYPES.concat(['__poison__', '__print__', '__draft__', '__trash__','__rolectx__', '__hpctx__', '__charctx__', '__cardctx__']);

  function setFilter(mode) {
    activeMode = mode;
    location.hash = mode ? mode : '';
    applyFilter();
  }

  // ── Публичный API фильтра — для внешних расширений ───────────────
  window.CardFilter = {
    setMode:    function (mode) { setFilter(mode || null); },
    toggleMode: function (mode) { setFilter(activeMode === mode ? null : mode); },
    getMode:    function () { return activeMode; },
    apply:      function () { applyFilter(); }
  };

  // ── Строим панель фильтров ────────────────────────────────────────
  function buildFilters() {
    var $bar = $('#filter-bar');

    // ── Ряд 1: «Все» ─────────────────────────────────────────────────
    var $row1 = $('<div>', { class: 'filter-row' }).appendTo($bar);
    $('<button>', { class: 'filter-btn active', text: t('all'), 'data-type': '__all__' })
      .on('click', function () { setFilter(null); })
      .appendTo($row1);

    // ── Ряд 2: фильтры по группам ────────────────────────────────────
    // Кнопки идут в порядке убывания количества карт с этим типом
    // (по уникальным id — qty не учитывается). Так у пользователя
    // под рукой самые «толстые» категории, а редкие (Роли, и т.п.)
    // отъезжают вправо.
    var typeCounts = {};
    $.each(ALL_TYPES, function (_, t) { typeCounts[t] = 0; });
    $.each(CARDS, function (_, card) {
      $.each(card.types || [], function (_, t) {
        if (typeCounts[t] != null) typeCounts[t] += 1;
      });
    });
    var sortedTypes = ALL_TYPES.slice().sort(function (a, b) {
      // Сначала count убывая; при равенстве — стабильно по исходному порядку
      // в TYPE_META (через индекс).
      var diff = typeCounts[b] - typeCounts[a];
      if (diff !== 0) return diff;
      return ALL_TYPES.indexOf(a) - ALL_TYPES.indexOf(b);
    });

    var $row2 = $('<div>', { class: 'filter-row' }).appendTo($bar);
    $.each(sortedTypes, function (_, type) {
      var meta = TYPE_META[type];
      $('<button>', {
        class: 'filter-btn',
        text: typeLabel(type),
        'data-type': type,
        css: { '--tag-color': meta.color }
      })
        .on('click', function () {
          setFilter(activeMode === type ? null : type);
        })
        .appendTo($row2);
    });

    // ── Ряд 3: фильтры по тегам ──────────────────────────────────────
    var $row3 = $('<div>', { class: 'filter-row' }).appendTo($bar);

    $('<button>', { class: 'filter-btn filter-btn--poison', text: t('poison'), 'data-type': '__poison__' })
      .on('click', function () {
        setFilter(activeMode === '__poison__' ? null : '__poison__');
      })
      .appendTo($row3);

    $('<button>', { class: 'filter-btn filter-btn--print', text: t('print'), 'data-type': '__print__' })
      .on('click', function () {
        setFilter(activeMode === '__print__' ? null : '__print__');
      })
      .appendTo($row3);

    $('<button>', { class: 'filter-btn filter-btn--draft', text: t('draft'), 'data-type': '__draft__' })
      .on('click', function () {
        setFilter(activeMode === '__draft__' ? null : '__draft__');
      })
      .appendTo($row3);

    $('<button>', { class: 'filter-btn filter-btn--trash', text: t('trash'), 'data-type': '__trash__' })
      .on('click', function () {
        setFilter(activeMode === '__trash__' ? null : '__trash__');
      })
      .appendTo($row3);

    $('<button>', { class: 'filter-btn filter-btn--rolectx', text: t('rolectx'), 'data-type': '__rolectx__' })
      .on('click', function () {
        setFilter(activeMode === '__rolectx__' ? null : '__rolectx__');
      })
      .appendTo($row3);

    $('<button>', { class: 'filter-btn filter-btn--hpctx', text: t('hpctx'), 'data-type': '__hpctx__' })
      .on('click', function () {
        setFilter(activeMode === '__hpctx__' ? null : '__hpctx__');
      })
      .appendTo($row3);

    $('<button>', { class: 'filter-btn filter-btn--charctx', text: t('charctx'), 'data-type': '__charctx__' })
      .on('click', function () {
        setFilter(activeMode === '__charctx__' ? null : '__charctx__');
      })
      .appendTo($row3);

    $('<button>', { class: 'filter-btn filter-btn--cardctx', text: t('cardctx'), 'data-type': '__cardctx__' })
      .on('click', function () {
        setFilter(activeMode === '__cardctx__' ? null : '__cardctx__');
      })
      .appendTo($row3);

    // ── Ряд 4: опции печати ──────────────────────────────────────────
    var $row4 = $('<div>', { class: 'filter-row filter-row--print-options' }).appendTo($bar);
    // Опции печати можно включить из URL (?printqty=1, ?printbacks=1),
    // как ?lang=en и ?proof=cmyk: так headless Chrome печатает очередь
    // 🖨 без клика по чекбоксу — app.html?printqty=1#__print__.
    var printParams = new URLSearchParams(window.location.search);
    var $cb = $('<input>', { type: 'checkbox', id: 'print-qty-checkbox', class: 'print-qty-checkbox' });
    $cb.on('change', function () {
      document.body.classList.toggle('print-qty-mode', this.checked);
    });
    if (printParams.get('printqty') === '1') $cb.prop('checked', true).trigger('change');
    $('<label>', { class: 'print-qty-label', 'for': 'print-qty-checkbox' })
      .append($cb, $('<span>', { 'data-i18n': 'printQty', text: t('printQty') }))
      .appendTo($row4);

    // Чекбокс «Печать рубашек» — после каждой страницы фронтов
    // wrapForPrint вставляет страницу с рубашками (см. ниже).
    var $backsCb = $('<input>', {
      type: 'checkbox',
      id:   'print-backs-checkbox',
      class: 'print-backs-checkbox'
    });
    $backsCb.on('change', function () {
      document.body.classList.toggle('print-backs-mode', this.checked);
    });
    if (printParams.get('printbacks') === '1') $backsCb.prop('checked', true).trigger('change');
    $('<label>', {
      class: 'print-backs-label',
      'for': 'print-backs-checkbox',
      'data-i18n-title': 'printBacksTip',
      title: t('printBacksTip')
    })
      .append($backsCb, $('<span>', { 'data-i18n': 'printBacks', text: t('printBacks') }))
      .appendTo($row4);

    // ── CMYK soft-proof через Fogra39 ICC ──────────────────────────
    // Тоггл подгружает styles/proof-cmyk-baked.css и тоглит
    // body.proof-cmyk-baked. Логика сидит в инлайн-скрипте app.html
    // (window.CmykProof.{on,off,toggle}); тут только UI.
    var $cmykCb = $('<input>', {
      type:  'checkbox',
      id:    'cmyk-proof-checkbox',
      class: 'cmyk-proof-checkbox'
    });
    $cmykCb.on('change', function () {
      if (window.CmykProof) window.CmykProof.toggle();
    });
    $('<label>', {
      class: 'cmyk-proof-label',
      'for': 'cmyk-proof-checkbox',
      'data-i18n-title': 'cmykTip',
      title: t('cmykTip')
    }).append(
      $cmykCb,
      $('<span>', { 'data-i18n': 'cmyk', text: t('cmyk') })
    ).appendTo($row4);

    // Синхронизация чекбокса с реальным состоянием:
    //   • при загрузке (если ?proof=cmyk был в URL — head-скрипт
    //     уже включил его до того, как мы построили UI)
    //   • при будущих изменениях через head-скрипт / URL
    function syncCmykCheckbox() {
      $cmykCb.prop('checked',
        !!(window.CmykProof && window.CmykProof.isOn()));
    }
    syncCmykCheckbox();
    document.addEventListener('cmyk-proof-change', syncCmykCheckbox);
  }

  // ── Закрытие зума кликом вне карточки или Escape ──────────────────
  $(document).on('click', function () {
    $('.card-item.is-zoomed').removeClass('is-zoomed');
  });
  $(document).on('keydown', function (e) {
    if (e.key === 'Escape') $('.card-item.is-zoomed').removeClass('is-zoomed');
  });

  // ── Статистика в шапке (общая, не зависит от фильтра) ───────────
  // activeCards — база для sidebar-статистики: без корзины и без черновиков.
  var activeCards = CARDS.filter(function (c) {
    return (c.tags || []).indexOf('trash') === -1;
  });

  // Блок .stats в шапке: все карты кроме корзины (черновики входят).
  var nonTrashCards = CARDS.filter(function (c) {
    return (c.tags || []).indexOf('trash') === -1;
  });
  $('#stat-types').text(nonTrashCards.length);
  $('#stat-total').text(nonTrashCards.reduce(function (sum, c) { return sum + (c.qty || 1); }, 0));

  // ── Статическая статистика по CARDS ──────────────────────────────
  function buildStats() {
    // Активные карты (без trash и draft) — для основной статистики
    var totalQty   = activeCards.reduce(function (sum, c) { return sum + (c.qty || 1); }, 0);
    var totalTypes = activeCards.length;

    // Делим активные карты на игровые и неигровые
    var playableCards = activeCards.filter(isPlayable);
    var otherCards    = activeCards.filter(function (c) { return !isPlayable(c); });

    var playableTypes = playableCards.length;
    var playableQty   = playableCards.reduce(function (s, c) { return s + (c.qty || 1); }, 0);
    var otherTypes    = otherCards.length;
    var otherQty      = otherCards.reduce(function (s, c) { return s + (c.qty || 1); }, 0);

    $('#stat-playable-types').text(playableTypes);
    $('#stat-playable-qty').text(playableQty);
    $('#stat-other-types').text(otherTypes);
    $('#stat-other-qty').text(otherQty);

    // Корзина в summary — только типов (qty не важна)
    var trashAll = CARDS.filter(function (c) { return (c.tags || []).indexOf('trash') !== -1; });
    $('#stat-trash-types').text(trashAll.length);

    // Считаем по группам — все карты кроме trash
    var groupStats = {};
    $.each(CARDS, function (_, card) {
      if ((card.tags || []).indexOf('trash') !== -1) return;
      var g = card.group || 'action';
      if (!groupStats[g]) groupStats[g] = { types: 0, qty: 0 };
      groupStats[g].types++;
      groupStats[g].qty += card.qty || 1;
    });

    var $tbody = $('#stats-table-body').empty();
    // Сортируем группы по убыванию qty (колонка «Карт»). Тай-брейк —
    // индекс в GROUP_ORDER, чтобы порядок при равенстве оставался
    // стабильным и предсказуемым.
    var sortedGroups = GROUP_ORDER.slice()
      .filter(function (g) { return !!groupStats[g]; })
      .sort(function (a, b) {
        var diff = groupStats[b].qty - groupStats[a].qty;
        if (diff !== 0) return diff;
        return GROUP_ORDER.indexOf(a) - GROUP_ORDER.indexOf(b);
      });
    $.each(sortedGroups, function (_, g) {
      var s = groupStats[g];
      var groupIsPlayable = NON_PLAYABLE_GROUPS.indexOf(g) === -1;
      // Процент считаем только от игровых карт; неигровые группы
      // (Роли, Персонажи) показывают «—» — они в общий пул не входят.
      var pct = groupIsPlayable
        ? (playableQty > 0 ? (s.qty / playableQty * 100).toFixed(1) + '%' : '—')
        : '—';
      $('<tr>', {
        class: groupIsPlayable ? '' : 'stats-row--non-playable'
      }).append(
        $('<td>', { text: groupLabel(g) }),
        $('<td>', { text: s.types }),
        $('<td>', { text: s.qty }),
        $('<td>', { text: pct })
      ).appendTo($tbody);
    });

    // Корзина — только в stats-summary (см. ниже), не в таблице
    var trashCards = CARDS.filter(function (c) { return (c.tags || []).indexOf('trash') !== -1; });

    // Псевдо-тег Draft — одна суммарная строка
    var draftCards = CARDS.filter(function (c) { return (c.tags || []).indexOf('draft') !== -1; });
    if (draftCards.length) {
      $('<tr>', { class: 'stats-row--pseudo' }).append(
        $('<td>', { text: t('draftRow') }),
        $('<td>', { text: draftCards.length }),
        $('<td>', { text: draftCards.reduce(function (s, c) { return s + (c.qty || 1); }, 0) }),
        $('<td>', { text: '—' })
      ).appendTo($tbody);
    }

    // ── Соотношение оружия к защите (только активные карты) ─────────
    var weaponQty = 0, defenseQty = 0;
    $.each(activeCards, function (_, card) {
      var qty = card.qty || 1;
      if (card.types.indexOf('weapon') !== -1)  weaponQty  += qty;
      if (card.types.indexOf('defense') !== -1) defenseQty += qty;
    });
    var ratio = defenseQty > 0 ? (weaponQty / defenseQty).toFixed(2) : '—';

    var ratioText = t('ratioText')(weaponQty, defenseQty, ratio);
    $('#stats-ratio').remove();
    $('<div>', { id: 'stats-ratio', class: 'stats-ratio' }).append(
      $('<p>', { class: 'stats-ratio-title', text: t('ratioTitle') }),
      $('<p>', { class: 'stats-ratio-value', text: ratioText })
    ).appendTo('.sidebar-stats');
  }

  // ── Печать: группируем карточки по 9 на страницу ─────────────────
  function wrapForPrint() {
    var isQtyMode = document.body.classList.contains('print-qty-mode');

    if (isQtyMode) {
      // Открываем клоны для видимых не-trash карт, чтобы они попали
      // в выборку и разложились по print-page вместе с оригиналами.
      $('#grid .card-item:not(.card--hidden):not([data-trash-real]):not([data-trash-pseudo]):not([data-demo-pseudo]):not(.card-print-clone)')
        .each(function () {
          var cardId = $(this).data('card-id');
          $('#grid .card-print-clone[data-card-id="' + cardId + '"]')
            .removeClass('card--hidden');
        });
    }

    // Карточки с тегом trash никогда не попадают в печатную версию —
    // ни real-копии в родных группах, ни pseudo-копии в Корзине.
    var $cards = $('#grid .card-item:not(.card--hidden)').filter(function () {
      var tags = ($(this).attr('data-tags') || '').split(/\s+/);
      return tags.indexOf('trash') === -1;
    });
    var pages = [];
    for (var i = 0; i < $cards.length; i += 9) {
      pages.push($cards.slice(i, i + 9));
    }
    $.each(pages, function (_, $group) {
      $group.wrapAll('<div class="print-page"></div>');
    });

    // Перед тем как принтер сделает первый layout-pass в @media print,
    // принудительно снимаем lazy у всех card-art (иначе они грузятся
    // прямо в процессе print flow'а и мешают замерам).
    $('#grid .card-art[loading="lazy"]').removeAttr('loading');

    layoutVisibleCardArt();

    // ── Печать рубашек ──
    // Если включён режим, после каждой страницы фронтов вставляем
    // зеркальную страницу-рубашку: те же 9 позиций в той же сетке,
    // но каждая карта заменена на media/backs/{group}.png.
    // Двусторонняя печать с duplex-flip укладывает их корректно.
    if (document.body.classList.contains('print-backs-mode')) {
      $('.print-page').each(function () {
        var $frontPage = $(this);
        var $backPage = $('<div>', { class: 'print-page print-page--back' });
        $frontPage.children('.card-item').each(function () {
          var group = $(this).attr('data-group');
          var img = (group === 'role')      ? 'media/backs/role.png'
                  : (group === 'character') ? 'media/backs/character.png'
                  :                            'media/backs/default.png';
          $('<div>', { class: 'card-item card-item--back' })
            .append($('<img>', {
              class: 'card-back-img',
              src: img,
              alt: '',
              draggable: false
            }).on('error', function () { $(this).hide(); }))
            .appendTo($backPage);
        });
        $frontPage.after($backPage);
      });
    }
  }

  function unwrapAfterPrint() {
    // Синтетические страницы-рубашки — выкидываем целиком, иначе при
    // повторной печати они задвоятся.
    $('.print-page--back').remove();
    // Возвращаем qty-клоны в скрытое состояние
    $('#grid .card-print-clone').addClass('card--hidden');
    $('.print-page').each(function () {
      $(this).replaceWith($(this).children());
    });
    layoutVisibleCardArt();
  }

  window.addEventListener('beforeprint', wrapForPrint);
  window.addEventListener('afterprint', unwrapAfterPrint);
  window.matchMedia('print').addEventListener('change', scheduleDescLayout);

  // ── Hash-роутинг для одиночной карты ─────────────────────────────
  // Формат хеша: #card-<ID>. По нему страница автоматически зумирует
  // карту (см. кнопку «поделиться» в zoom-режиме). Хеши вида
  // VALID_MODES обрабатываются отдельно как фильтр (см. ниже).
  function zoomCardById(cardId) {
    if (cardId == null) return;
    // Предпочитаем настоящую карту из её родной группы; pseudo-копия
    // в Корзине — запасной вариант на случай если real-копии нет.
    var $target = $('#grid .card-item[data-card-id="' + cardId + '"]:not([data-trash-pseudo]):not([data-demo-pseudo]):not(.card-print-clone)').first();
    if (!$target.length) {
      $target = $('#grid .card-item[data-card-id="' + cardId + '"]:not(.card-print-clone)').first();
    }
    if (!$target.length) return;

    // Если карта скрыта активным фильтром — снимаем фильтр.
    if ($target.hasClass('card--hidden')) {
      setFilter(null);
    }

    // Закрываем все остальные зумы и открываем нужный.
    $('.card-item.is-zoomed').not($target).removeClass('is-zoomed');
    $target.addClass('is-zoomed');
    positionArtReview($target[0]);

    // Прокручиваем карту в видимую область.
    setTimeout(function () {
      if ($target[0].scrollIntoView) {
        $target[0].scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }, 50);
  }

  function applyCardHashIfAny() {
    var m = /^card-(\d+)$/.exec(location.hash.replace(/^#/, ''));
    if (m) zoomCardById(m[1]);
  }

  // Если кто-то меняет hash вручную / через back-forward / через
  // клик по другой share-ссылке — переоткрываем нужную карту.
  $(window).on('hashchange', applyCardHashIfAny);

  // ── Динамические свойства карт ────────────────────────────────────
  // hasRoleContext: true когда в icons есть 'rolectx'
  // hasHpCtx:      true когда в icons есть 'hpctx'
  // hasCharCtx:    true когда в icons есть 'charctx'
  // hasCardCtx:    true когда в icons есть 'cardctx'
  CARDS.forEach(function (card) {
    Object.defineProperty(card, 'hasRoleContext', {
      get: function () { return (this.icons || []).indexOf('rolectx') !== -1; },
      enumerable: false,
      configurable: true
    });
    Object.defineProperty(card, 'hasHpCtx', {
      get: function () { return (this.icons || []).indexOf('hpctx') !== -1; },
      enumerable: false,
      configurable: true
    });
    Object.defineProperty(card, 'hasCharCtx', {
      get: function () { return (this.icons || []).indexOf('charctx') !== -1; },
      enumerable: false,
      configurable: true
    });
    Object.defineProperty(card, 'hasCardCtx', {
      get: function () { return (this.icons || []).indexOf('cardctx') !== -1; },
      enumerable: false,
      configurable: true
    });
    Object.defineProperty(card, 'hasTodo', {
      get: function () {
        return (this.desc || '').toLowerCase().indexOf('todo') !== -1 ||
               (this.img  || '').indexOf('card_todo.png') !== -1;
      },
      enumerable: false,
      configurable: true
    });
  });

  // ── Переключение языка ────────────────────────────────────────────
  // Грид строится один раз, поэтому смена языка не перестраивает
  // карточки, а обновляет в них текстовые узлы: заголовок, жёлтую
  // плашку описания и теги типов. Всё остальное (арт, иконки, маска,
  // позиция плашки) остаётся на месте.
  //
  // Кнопки спецрежимов фильтра — по data-type; кнопки типов карт
  // берут подпись из typeLabel().
  var FILTER_LABEL_KEY = {
    '__all__':      'all',
    '__poison__':   'poison',
    '__print__':    'print',
    '__draft__':    'draft',
    '__trash__':    'trash',
    '__rolectx__':  'rolectx',
    '__hpctx__':    'hpctx',
    '__charctx__':  'charctx',
    '__cardctx__':  'cardctx'
  };

  function applyLanguage(lang) {
    LANG = (lang === 'en') ? 'en' : 'ru';
    document.documentElement.setAttribute('lang', LANG);
    document.title = t('docTitle');
    renderServerStatus();

    // Статические строки разметки и подписи, созданные из JS.
    $('[data-i18n]').each(function () {
      $(this).text(t($(this).attr('data-i18n')));
    });
    $('[data-i18n-title]').each(function () {
      $(this).attr('title', t($(this).attr('data-i18n-title')));
    });
    // Ссылка на правила ведёт в свой файл: rules.html / rules-en.html.
    $('[data-i18n-href]').each(function () {
      $(this).attr('href', t($(this).attr('data-i18n-href')));
    });
    $('[data-review-id]').each(function () {
      var url = new URL(t('reviewHref'), document.baseURI);
      url.searchParams.set('card', this.dataset.reviewId);
      this.href = url.href;
    });

    // Кнопки фильтров.
    $('.filter-btn').each(function () {
      var $btn = $(this);
      var type = $btn.attr('data-type');
      if (FILTER_LABEL_KEY[type]) $btn.text(t(FILTER_LABEL_KEY[type]));
      else if (TYPE_META[type])   $btn.text(typeLabel(type));
    });

    // Разделители групп.
    $('[data-group-divider]').each(function () {
      var $div = $(this);
      $div.children('.group-divider-label').text(groupLabel($div.data('group-divider')));
    });

    // Карточки — включая qty-клоны и pseudo-копии в Корзине.
    $('#grid .card-item').each(function () {
      var $el = $(this);
      var card = CARD_BY_ID[String($el.attr('data-card-id'))];
      if (!card) return;

      $el.find('.card-title').first().text(cardTitle(card));
      $el.find('.card-subtitle').first().text(cardSubtitle(card) || '');

      var $oldWrap = $el.find('.card-desc-wrap').first();
      var $newWrap = buildDescWrap(card);
      if ($oldWrap.length && $newWrap) $oldWrap.replaceWith($newWrap);

      // .card-types меняем точечно: рядом в футере живут qty и share.
      $el.find('.card-types').first()
         .replaceWith(buildTypeTags(card.types, card.tags || []));
    });

    buildStats();
    applyFilter();

    // Синхронизируем URL — чтобы ссылкой на английскую версию можно
    // было поделиться и чтобы перезагрузка сохраняла выбор.
    try {
      var url = new URL(location.href);
      if (LANG === 'en') url.searchParams.set('lang', 'en');
      else               url.searchParams.delete('lang');
      history.replaceState(null, '', url);
    } catch (e) { /* ignore старые браузеры */ }

    $('.lang-btn').each(function () {
      $(this).toggleClass('active', $(this).attr('data-lang') === LANG);
    });
  }

  $(document).on('click', '.lang-btn', function () {
    applyLanguage($(this).attr('data-lang'));
  });

  // Публичный API — для отладки из консоли и внешних расширений.
  window.CardLang = {
    get: function () { return LANG; },
    set: applyLanguage
  };

  // ── Инициализация ─────────────────────────────────────────────────
  buildCardTextPickers();
  buildFilters();
  buildStats();

  // Восстанавливаем фильтр из hash (если он валидный режим)
  var hashMode = location.hash.replace(/^#/, '');
  if (hashMode && VALID_MODES.indexOf(hashMode) !== -1) {
    activeMode = hashMode;
  }
  applyFilter();

  // Локализуем статику разметки и подсвечиваем активную кнопку языка.
  // Карточки на этот момент уже собраны нужным языком — LANG читается
  // из URL до рендера — но строки в app.html лежат по-русски.
  applyLanguage(LANG);

  // Hash вида card-<ID> — зумим карту после применения фильтра.
  applyCardHashIfAny();

  // При смене гарнитуры может прийти ещё одна порция шрифтов после первого замера.
  if (document.fonts) document.fonts.addEventListener('loadingdone', scheduleDescLayout);

  // ── Embed-режим: ?embed=<ID> ──────────────────────────────────────
  // Скрывает весь UI и показывает одну карту на белом фоне —
  // удобно для вставки в <iframe> на других страницах.
  if (EMBED_ID) {
    document.body.classList.add('embed-mode');
    $('#grid .card-item').each(function () {
      var $el = $(this);
      if (String($el.data('card-id')) !== EMBED_ID) {
        $el.addClass('card--hidden');
      } else {
        $el.removeClass('card--hidden');
      }
    });
    $('[data-group-divider]').addClass('group-divider--hidden');
  } else {
    checkHealth();
    loadArtStatuses();
    // Раз в 10 с проверяем /health; сервер поднялся после старта страницы —
    // подтягиваем статусы арта.
    setInterval(async function () {
      var changed = await checkHealth();
      if (changed && serverUp && artLoadMessage) {
        artLoadMessage = 'artLoading';
        loadArtStatuses();
      }
    }, 10000);
  }

});
