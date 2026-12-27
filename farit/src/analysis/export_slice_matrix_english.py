"""English standalone copy of the saved matrix; no rescoring or data changes."""
from pathlib import Path
import json
import re
from bs4 import BeautifulSoup

R=Path(__file__).resolve().parents[3]
S=R/'farit/src/analysis'
source=R/'farit/results/s4_slice_matrix_goldv13.html'
soup=BeautifulSoup(source.read_text(),'html.parser')
data=soup.find('script',id='matrix-data').string
css=soup.style.string
script=(S/'s4_slice_view.js').read_text()
translations={
 'Текстовый слой':'Text layer','Метод':'Method','Документ':'Document','Поле':'Field',
 'Число gold targets':'Gold target count','Нет':'None','Один':'One','Два и более':'Two or more',
 'Число gold pages':'Gold page count','Одна':'One','Две и более':'Two or more',
 'Evidence не требуется':'Evidence not required','Один фрагмент достаточен':'One excerpt is sufficient',
 'Нужно несколько фрагментов':'Multiple excerpts required','Предпосылки не описаны registry':'Premise roles not described by registry',
 'Флаг установлен':'Flag set','Флаг не установлен':'Flag not set','Все':'All','Оси:':'Axes:',
 'Выбрано':'Selected','полей из':'fields from','документов;':'documents;', 'ответов method':'outputs, method',
 'Нет полей для этого сочетания фильтров. Это не 0% успехов.':'No fields match these filters. This does not mean a 0% success rate.',
 'Показать оси':'Show axes','Показаны':'Showing','из':'of',
 'ответов. Раскройте evidence, чтобы увидеть цитаты, метки и служебные замечания.':'outputs. Expand evidence for quotes, labels and evaluator notes.',
 'нет ответа':'no output','Все применимые проверки пройдены':'All applicable axes pass',
 'Открыть evidence':'Open evidence','Нет цитаты':'No citation'
}
for ru,en in sorted(translations.items(),key=lambda x:len(x[0]),reverse=True):script=script.replace(ru,en)
assert not re.search('[А-Яа-яЁё]',script)
body='''<h1>Gold categories and extraction results</h1>
<p>Saved S4 outputs, M1–M6, development split, gold v1.3. The former <strong>49 “derived” cases</strong> comprise <strong>39 ONTOLOGY, 4 COMPOSITION_IMPLIED and 6 ABSENT</strong>. ABSENT is not premise-based inference. The full matrix also includes <strong>91 EXPLICIT</strong> cases.</p>
<p>Filters select the same document/field cases across methods. All four gold kinds remain separate. The current snapshot and original thresholds are unchanged; annotation proposals in the accompanying reports have not been applied. COMPOSITION_IMPLIED counts are gold labels, not four independently validated reasoning tasks.</p>
<details><summary>Methods</summary><ul><li>M1: all fields in one whole-document request.</li><li>M2: one request per field.</li><li>M3: verification of M1 citations with context.</li><li>M4: inherited rules, no LLM.</li><li>M5: a simple LLM verifier of M1 outputs.</li><li>M6: field-specific requests routed to sections.</li></ul></details>
<details><summary>How to read the slices and scores</summary><ul><li>Gold targets are accepted excerpts; multiple targets may be alternatives rather than required premises.</li><li>Gold pages list possible evidence locations; multiple pages do not necessarily require cross-page reasoning.</li><li>Registry requirement describes the evaluator's role groups. An unresolved registry uses fallback; it is not itself proof of incorrect gold.</li><li>Answer: state and value pass. Answer + localization: page, span and bbox also pass. Strict joint: all seven axes pass. N/A is neutral in these cumulative checks.</li><li>Individual axis rates exclude N/A from the denominator; undecidable counts as non-passing.</li><li>Fields within a document are dependent. A zero joint score does not establish a reasoning failure. Small slices describe this gold and one saved run, not general model capability.</li><li>DIRECT in a NOT_STATED prediction may be a technical default; derivation and support are then not applicable. It does not imply a direct citation exists.</li></ul></details>
<div class="controls" id="filters"></div><button id="reset" type="button">Reset filters</button>
<p class="status" id="selection" aria-live="polite"></p>
<h2>Selected slice</h2><p class="muted">Cells show passes / fields in the group (percentage). Docs counts distinct documents. Native and OCR are shown separately.</p>
<div class="scroll"><table><thead><tr><th>Gold kind</th><th>Method</th><th>Layer</th><th>n</th><th>Docs</th><th>Answer</th><th>Answer + localization</th><th>Strict joint</th><th>Axes</th></tr></thead><tbody id="summary"></tbody></table></div>
<section id="axis-panel" hidden><h2 id="axis-title"></h2><p id="axis-note">Axis rate = satisfied / applicable. N/A is excluded from applicable; undecidable and violated are included.</p><div class="scroll"><table><thead><tr><th>Axis</th><th>Satisfied / applicable</th><th>Violated</th><th>Undecidable</th><th>N/A</th></tr></thead><tbody id="axes"></tbody></table></div></section>
<h2>Individual outputs in the selected slice</h2><p id="instance-count" class="muted"></p>
<div class="scroll"><table><thead><tr><th>Document / field</th><th>Gold kind</th><th>Method / layer</th><th>Gold → prediction</th><th>Non-passing axes</th><th>Evidence</th></tr></thead><tbody id="instances"></tbody></table></div>
<button type="button" id="show-all">Show all selected outputs</button>
<p class="muted">This file contains the saved data and display code. No network, backend, source PDFs or model runtime is required. Gold/evaluator notes are source annotations and may contain historical provenance. This matrix is not independent manual adjudication of the gold.</p>'''
result='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Gold categories and extraction results</title><style>'+css+'</style></head><body><main>'+body+'</main><script type="application/json" id="matrix-data">'+data+'</script><script>'+script+'</script></body></html>'
out=R/'farit/results/s4_slice_matrix_goldv13_en.html';out.write_text(result)
parsed=BeautifulSoup(result,'html.parser')
assert json.loads(parsed.find('script',id='matrix-data').string)==json.loads(data)
assert not parsed.find_all(['img','link']) and not parsed.select('script[src]')
assert '/Users/' not in result
print(f'PASS English standalone matrix; source dataset unchanged; {out.stat().st_size} bytes')
