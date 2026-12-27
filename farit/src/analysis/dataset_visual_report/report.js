(() => {
  'use strict';
  const data = JSON.parse(document.getElementById('report-data').textContent);
  const panels = Array.from(document.querySelectorAll('.tab-panel'));
  const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
  const validViews = new Set(panels.map(panel => panel.id));

  function activateView(view, scroll = true) {
    if (!validViews.has(view)) view = 'overview';
    for (const panel of panels) panel.hidden = panel.id !== view;
    for (const tab of tabs) {
      const selected = tab.dataset.view === view;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
    }
    if (location.hash !== '#' + view) history.replaceState(null, '', '#' + view);
    if (scroll) window.scrollTo({ top: 0, behavior: 'auto' });
  }

  document.querySelectorAll('[data-view]').forEach(button => {
    button.addEventListener('click', () => activateView(button.dataset.view));
  });
  tabs.forEach((tab, index) => {
    tab.addEventListener('keydown', event => {
      let target;
      if (event.key === 'ArrowDown' || event.key === 'ArrowRight') target = (index + 1) % tabs.length;
      if (event.key === 'ArrowUp' || event.key === 'ArrowLeft') target = (index - 1 + tabs.length) % tabs.length;
      if (event.key === 'Home') target = 0;
      if (event.key === 'End') target = tabs.length - 1;
      if (target === undefined) return;
      event.preventDefault();
      activateView(tabs[target].dataset.view);
      tabs[target].focus();
    });
  });
  window.addEventListener('hashchange', () => activateView(location.hash.slice(1)));
  activateView(location.hash.slice(1), false);

  const native = data.tacNative;
  let xmlCase = native.cases[0];
  let xmlBlock = 'Mentions';
  const blockMeaning = {
    Text: 'Исходный текст внутри Section. Именно в этих распарсенных строках считаются Mention.start и Mention.len. Аннотации перечислены отдельно от текста.',
    Mentions: 'Каждый Mention — конкретное вхождение с координатами. Тип AdverseReaction обозначает реакцию, а Severity и Factor — другие роли. Повторы получают разные ID.',
    Relations: 'Relation соединяет два Mention ID через arg1 и arg2. Здесь RL1 связывает M7 с M6, RL2 — M25 с M24. Effect в данном файле связывает реакцию с тяжестью, а не препарат с причиной события.',
    Reactions: 'Документный список строк реакций по правилам TAC. Reaction не содержит start/len/section и не ссылается на Mention ID. Вложенный Normalization даёт соответствие MedDRA.'
  };
  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function renderNativeXml() {
    const block = native.blocks[xmlBlock];
    const source = document.getElementById('tac-xml-source');
    const selectedIds = new Set([
      ...xmlCase.mentions, ...xmlCase.relations, xmlCase.reaction,
      ...xmlCase.normalizations.map(normalization => normalization.id)
    ]);
    source.replaceChildren();
    block.xml.split(/\r?\n/).forEach((line, index) => {
      const linked = [...selectedIds].some(id => line.includes(`id="${id}"`)) ||
        (xmlBlock === 'Text' && xmlCase.mention_rows.some(row => line.includes(row.attributes.str)));
      const row = element('div', 'xml-line' + (linked ? ' is-linked' : ''));
      const number = element('span', 'xml-line-number', String(block.line_start + index));
      number.setAttribute('aria-hidden', 'true');
      row.append(number, element('code', 'xml-line-content', line));
      source.append(row);
    });
    source.dataset.block = xmlBlock;
    document.getElementById('xml-source-title').textContent = 'Оригинальный блок ' + xmlBlock;
    document.getElementById('xml-block-explanation').textContent = blockMeaning[xmlBlock];
    document.querySelectorAll('[data-xml-block]').forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.xmlBlock === xmlBlock));
    });
    const marked = source.querySelector('.is-linked');
    if (marked && source.getBoundingClientRect().height) {
      source.scrollTop += marked.getBoundingClientRect().top - source.getBoundingClientRect().top - 35;
    }
  }
  function renderNativeCase() {
    document.getElementById('xml-case-summary').textContent = xmlCase.summary;
    document.getElementById('xml-case-takeaway').textContent = xmlCase.takeaway;
    const contexts = document.getElementById('xml-case-contexts');
    contexts.replaceChildren();
    for (const row of xmlCase.mention_rows) {
      const attrs = row.attributes;
      const card = element('div', 'native-context');
      card.append(element('strong', '', `${attrs.id} · ${attrs.type} · ${attrs.section}`));
      const paragraph = element('p', 'native-context-text');
      let cursor = 0;
      paragraph.append(document.createTextNode('…'));
      for (const span of row.spans) {
        const left = span.start - row.context_start;
        const right = left + span.length;
        paragraph.append(document.createTextNode(row.context.slice(cursor, left)));
        paragraph.append(element('mark', 'mark-anchor', row.context.slice(left, right)));
        cursor = right;
      }
      paragraph.append(document.createTextNode(row.context.slice(cursor) + '…'));
      card.append(paragraph);
      const spanNotation = row.spans.map(span => `${attrs.section}[${span.start}:${span.start + span.length}]`).join(' + ');
      card.append(element('code', 'offset-formula', `${spanNotation} → ${JSON.stringify(row.slice)}`));
      contexts.append(card);
    }
    const relationBox = document.getElementById('xml-native-relation');
    relationBox.replaceChildren();
    if (xmlCase.relation_rows.length) {
      relationBox.append(element('p', 'small', 'Явная связь в оригинальном XML:'));
      relationBox.append(element('pre', '', xmlCase.relation_rows.map(row => row.xml).join('\n')));
    } else {
      relationBox.append(element('p', 'small', 'У этих двух mentions нет исходящих native Relations. Это не утверждение об отсутствии любой дополнительной информации в тексте.'));
    }
    const primary = xmlCase.mention_rows[0].attributes;
    document.getElementById('xml-primary-caption').textContent = `${primary.id}: ${primary.str}`;
    const fieldMeanings = {
      id: 'Локальный идентификатор вхождения внутри этого файла.',
      section: 'ID раздела, в тексте которого находится вхождение.',
      type: 'Роль этого фрагмента в native разметке.',
      start: 'Начальная позиция в строке Section, с нуля.',
      len: 'Длина размеченного фрагмента в символах.',
      str: 'Размеченная строка; при восстановлении пробелы нормализуются по правилам scorer.'
    };
    const fields = document.getElementById('xml-mention-fields');
    fields.replaceChildren();
    for (const [key, explanation] of Object.entries(fieldMeanings)) {
      fields.append(element('dt', '', `${key}="${primary[key]}"`), element('dd', '', explanation));
    }
    document.getElementById('xml-selected-reaction').textContent = xmlCase.reaction_xml;
    document.getElementById('xml-mapping-disclosure').textContent =
      `Наше сопоставление по строке без учёта регистра: ${xmlCase.matched_mentions_by_casefolded_string.join(', ')} ↔ ${xmlCase.reaction}. В XML нет такой ссылки между ID; совпадение номеров тоже ничего не связывает.`;
    document.querySelectorAll('[data-xml-case]').forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.xmlCase === xmlCase.id));
    });
    document.getElementById('tac-xml-lab').dataset.selectedCase = xmlCase.id;
    renderNativeXml();
  }
  document.querySelectorAll('[data-xml-block]').forEach(button => {
    button.addEventListener('click', () => { xmlBlock = button.dataset.xmlBlock; renderNativeXml(); });
  });
  document.querySelectorAll('[data-xml-case]').forEach(button => {
    button.addEventListener('click', () => {
      xmlCase = native.cases.find(candidate => candidate.id === button.dataset.xmlCase);
      renderNativeCase();
    });
  });
  document.querySelectorAll('[data-view="tac"]').forEach(button => button.addEventListener('click', renderNativeXml));
  document.getElementById('xml-normalization-pair').textContent = native.normalization_pair.map(row => row.xml).join('\n\n');
  renderNativeCase();

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = filename;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  document.getElementById('download-tac-xml').addEventListener('click', () => {
    const bytes = Uint8Array.from(atob(native.raw_base64), character => character.charCodeAt(0));
    downloadBlob(new Blob([bytes], { type: 'application/xml' }), native.file);
  });
  for (const dataset of ['conditional', 'multi']) {
    const formatted = JSON.stringify(data.nativeRecords[dataset], null, 2) + '\n';
    document.getElementById(`${dataset}-original-record`).textContent = formatted;
    document.querySelector(`[data-download-record="${dataset}"]`).addEventListener('click', () => {
      const id = dataset === 'conditional' ? data.conditional.id : data.multi.uid;
      downloadBlob(new Blob([formatted], { type: 'application/json;charset=utf-8' }), id + '.json');
    });
  }

  const tacAttachment = document.getElementById('tac-attachment');
  const tacResultBox = document.getElementById('tac-result-box');
  document.querySelectorAll('[data-tac-mode]').forEach(button => {
    button.addEventListener('click', () => {
      const missing = button.dataset.tacMode === 'missing';
      document.querySelectorAll('[data-tac-mode]').forEach(peer => {
        peer.setAttribute('aria-pressed', String(peer === button));
      });
      tacAttachment.classList.toggle('is-missing', missing);
      tacResultBox.classList.toggle('attention', missing);
      document.getElementById('tac-edge-caption').textContent = missing ? 'Связь пропущена' : 'Negated → Factor';
      document.getElementById('tac-result-text').textContent = missing ? 'Оценщик обнаруживает пропуск' : 'Соответствует gold';
    });
  });

  const conditionInputs = Array.from(document.querySelectorAll('[data-condition]'));
  function updateConditionScore() {
    const count = conditionInputs.filter(input => input.checked).length;
    const score = data.conditional.scoresByCount[String(count)];
    const percentage = score * 100;
    document.getElementById('conditional-score').textContent =
      percentage.toLocaleString('ru-RU', { maximumFractionDigits: 1 }) + '%';
    document.getElementById('conditional-meter').style.width = percentage + '%';
    const status = document.getElementById('condition-status');
    status.dataset.selectedConditions = String(count);
    status.dataset.score = String(score);
    if (count === 4) {
      status.textContent = 'Сохранены все 4 условия: искусственный ответ совпадает с reference.';
    } else if (count === 0) {
      status.textContent = 'Условия потеряны полностью. Основной ответ yes всё ещё совпадает, но официальный score с условиями равен нулю.';
    } else {
      status.textContent = `Сохранено условий: ${count} из 4. Основной ответ yes не изменился, но потеря части условий снижает conditional score.`;
    }
  }
  conditionInputs.forEach(input => input.addEventListener('change', updateConditionScore));
  updateConditionScore();

  const multiCaptions = [
    'Проверяем Wheelabrator в Table 3. Все три показанных года проходят условие > 0.',
    'По тем же годам берём Fuel из Table 1: 603, 649 и 628. Совпадение года связывает значения между таблицами.',
    'Выполняем gold-программу add → add → divide. Среднее равно 626.66667 после округления до пяти знаков.'
  ];
  document.querySelectorAll('[data-multi-step]').forEach(button => {
    button.addEventListener('click', () => {
      const step = Number(button.dataset.multiStep);
      document.querySelectorAll('[data-multi-step]').forEach(peer => {
        peer.setAttribute('aria-pressed', String(peer === button));
      });
      document.querySelectorAll('[data-wheel]').forEach(cell => cell.classList.toggle('is-highlight', step < 2));
      document.querySelectorAll('[data-fuel]').forEach(cell => cell.classList.toggle('is-highlight', step >= 1));
      document.getElementById('multi-year-links').classList.toggle('is-active', step >= 1);
      document.getElementById('multi-formula').classList.toggle('is-dim', step !== 2);
      document.getElementById('multi-step-caption').textContent = multiCaptions[step];
    });
  });

  document.getElementById('tac-native-json').textContent = JSON.stringify(data.tac.gold, null, 2);
  document.getElementById('conditional-native-json').textContent = JSON.stringify({
    id: data.conditional.id, answers: data.conditional.gold
  }, null, 2);
  document.getElementById('multi-native-json').textContent = JSON.stringify(data.multi.qa, null, 2);

  let detailsBeforePrint = [];
  window.addEventListener('beforeprint', () => {
    detailsBeforePrint = Array.from(document.querySelectorAll('details')).map(node => [node, node.open]);
    detailsBeforePrint.forEach(([node]) => { node.open = true; });
  });
  window.addEventListener('afterprint', () => {
    detailsBeforePrint.forEach(([node, wasOpen]) => { node.open = wasOpen; });
    detailsBeforePrint = [];
  });
  document.getElementById('print-report').addEventListener('click', () => window.print());
})();
