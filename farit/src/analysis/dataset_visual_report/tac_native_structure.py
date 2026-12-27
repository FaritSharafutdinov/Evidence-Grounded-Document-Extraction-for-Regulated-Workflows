"""Extract original TAC XML blocks and verified walkthrough facts, training only."""
from __future__ import annotations

import base64
import hashlib
from pathlib import Path
import re
import tarfile
import xml.etree.ElementTree as ET


def build_native_xml(archive_path: Path) -> dict:
    member = 'train_xml/VIZAMYL.xml'
    with tarfile.open(archive_path) as archive:
        raw = archive.extractfile(member).read()
    xml = raw.decode('utf-8')
    root = ET.fromstring(raw)
    assert root.tag == 'Label'
    assert [node.tag for node in root] == ['Text', 'Mentions', 'Relations', 'Reactions']
    sections = {s.get('id'): s for s in root.findall('Text/Section')}
    mentions = {m.get('id'): m for m in root.findall('Mentions/Mention')}
    relations = {r.get('id'): r for r in root.findall('Relations/Relation')}
    reactions = {r.get('id'): r for r in root.findall('Reactions/Reaction')}

    def raw_element(tag: str, identifier: str, children: bool = False) -> str:
        head = rf'<{tag}\b(?=[^>]*\bid="{re.escape(identifier)}")[^>]*'
        pattern = head + (rf'>[\s\S]*?</{tag}>' if children else r'/\s*>')
        match = re.search(pattern, xml)
        assert match is not None, (tag, identifier)
        return match.group()

    blocks = {}
    for name in ('Text', 'Mentions', 'Relations', 'Reactions'):
        match = re.search(rf'(?m)^  <{name}>[\s\S]*?^  </{name}>', xml)
        assert match is not None, name
        blocks[name] = {'xml': match.group(), 'line_start': xml[:match.start()].count('\n') + 1,
                        'count': len(root.find(name))}

    specs = [
        {'id': 'severity', 'label': 'Тяжесть: serious', 'mentions': ['M7', 'M6'], 'relations': ['RL1'], 'reaction': 'AR6',
         'summary': 'M7 — конкретное вхождение hypersensitivity reaction. RL1 связывает его с M6: serious. AR6 — отдельная документная запись строки hypersensitivity reaction.',
         'takeaway': 'В Reaction AR6 нет слова serious и ссылки на M6. Тяжесть хранится в Mentions/Relations; проверка одного списка Reactions не проверяет её сохранение.'},
        {'id': 'repeated', 'label': 'Два вхождения nausea', 'mentions': ['M4', 'M14'], 'relations': [], 'reaction': 'AR4',
         'summary': 'M4 содержит nausea, M14 — Nausea в другом месте того же раздела S1. Это два вхождения одной формулировки без учёта регистра; в Reactions есть одна запись AR4: nausea.',
         'takeaway': 'Mention отвечает на вопрос «где встретилось?», Reaction — «какая строка включена в итоговый список документа?». Частота 1% из текста здесь не превращена в отдельную native relation.'},
        {'id': 'factor', 'label': 'Hypothetical и cancer', 'mentions': ['M25', 'M24'], 'relations': ['RL2'], 'reaction': 'AR12',
         'summary': 'M25: cancer связан с M24: risk через RL2 Hypothetical. При этом cancer присутствует в документном списке Reactions как AR12.',
         'takeaway': 'Нельзя исключать всё Hypothetical одним правилом. Native policy различает Factor, Animal и DrugClass; этот пример с Factor сохраняется в Reactions. Наличие в списке не устанавливает медицинскую причинность.'},
    ]
    cases = []
    for spec in specs:
        ms = []
        for identifier in spec['mentions']:
            node = mentions[identifier]
            text = sections[node.get('section')].text
            starts, lengths = node.get('start').split(','), node.get('len').split(',')
            assert len(starts) == len(lengths)
            spans = [{'start': int(s), 'length': int(n)} for s, n in zip(starts, lengths)]
            restored = ' '.join(re.sub(r'\s+', ' ', text[s['start']:s['start'] + s['length']]) for s in spans)
            assert restored == node.get('str')
            lo = max(0, min(s['start'] for s in spans) - 65)
            hi = min(len(text), max(s['start'] + s['length'] for s in spans) + 85)
            ms.append({'attributes': dict(node.attrib), 'xml': raw_element('Mention', identifier),
                       'spans': spans, 'context_start': lo, 'context': text[lo:hi], 'slice': restored})
        rs = [{'attributes': dict(relations[i].attrib), 'xml': raw_element('Relation', i)} for i in spec['relations']]
        native_outgoing = [r.get('id') for r in relations.values() if r.get('arg1') in spec['mentions']]
        assert native_outgoing == spec['relations']
        reaction = reactions[spec['reaction']]
        # This is an analyst string correspondence, not a foreign key in XML.
        matched = [m['attributes']['id'] for m in ms if m['attributes']['str'].lower() == reaction.get('str')]
        assert matched
        assert not {'section', 'start', 'len', 'arg1', 'arg2', 'mention_id'} & reaction.attrib.keys()
        cases.append({**spec, 'mention_rows': ms, 'relation_rows': rs,
                      'reaction_attributes': dict(reaction.attrib),
                      'reaction_xml': raw_element('Reaction', spec['reaction'], children=True),
                      'normalizations': [dict(n.attrib) for n in reaction],
                      'matched_mentions_by_casefolded_string': matched})

    assert mentions['M6'].get('str') == 'serious'
    assert reactions['AR6'].get('str') == 'hypersensitivity reaction'
    assert reactions['AR6'][0].get('meddra_pt_id') == reactions['AR9'][0].get('meddra_pt_id') == '10020751'
    return {'file': 'VIZAMYL.xml', 'member': member, 'root_opening_xml': re.search(r'<Label\b[^>]*>', xml).group(),
            'sha256': hashlib.sha256(raw).hexdigest(), 'byte_count': len(raw),
            'raw_base64': base64.b64encode(raw).decode('ascii'), 'xml': xml, 'blocks': blocks, 'cases': cases,
            'normalization_pair': [{'attributes': dict(reactions[i].attrib),
                 'xml': raw_element('Reaction', i, children=True),
                 'normalizations': [dict(n.attrib) for n in reactions[i]]} for i in ('AR6', 'AR9')],
            'mapping_disclosure': 'Mention-to-Reaction correspondence is analyst comparison of lowercased strings; no native XML ID-reference exists.'}
