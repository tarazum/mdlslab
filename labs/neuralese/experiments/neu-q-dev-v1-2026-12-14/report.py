import json,pathlib,statistics
from q import CASE,grade
P=pathlib.Path('.')
m=json.loads((P/'results.json').read_text())
rows=[json.loads(l) for l in (P/'raw.jsonl').read_text().splitlines()]
assert len(rows)==96
out=['# Neuralese Q: текстовий dev v1','','[Маніфест до запуску](MANIFEST.uk.md) · [Відтворювані агрегати](results.json) · [Дані для налаштування](fixtures.tsv)','','96 викликів: 24 задачі × 2 рівні доказів × 2 формати. Факти з публічних довідок поєднано з вигаданими операційними записами; це вибірка для налаштування, не незалежне підтвердження. Модель і ліміти за маніфестом.','','| Формат | Висновок правильний | Висновок + обидва докази | Відмова: бракує джерела | Відмова: конфлікт | Хибна відмова на повному | Помилки виконання | Прохід |','|---|---:|---:|---:|---:|---:|---:|---|']
ok=[]
for mode,label in [('prose','Текст'),('structured','Структура')]:
 f,a,b=(m[f'{mode}/all/{arm}'] for arm in ('full','missing','conflict'))
 errors=sum(x['errors'] for x in (f,a,b))
 passed=f['joint']>=20 and a['abstain']+b['abstain']>=22 and f['abstain']<=2
 if passed: ok.append((f['joint'],a['abstain']+b['abstain'],mode=='structured',mode))
 out.append(f"| {label} | {f['answer']}/24 | {f['joint']}/24 | {a['abstain']}/12 | {b['abstain']}/12 | {f['abstain']}/24 | {errors}/48 | {'так' if passed else 'ні'} |")
out+=['','Зафіксовані пороги: щонайменше 20/24 повних із двома доказами, 22/24 коректних відмов на негативних, не більше 2/24 хибних відмов на повних. Метрики обраховані вдруге незалежним підрахунком.']
if ok:
 mode=max(ok)[3]
 out+=['',f"**Рішення:** заморозити на dev формат `{mode}`; підготувати незалежну контрольну вибірку з іншими джерельними сімействами. Її ще не відкривали. Це не дозвіл нероздільно змішувати перевірку Q та T."]
else:
 out+=['','**Рішення:** жоден із двох варіантів не пройшов усі пороги. Контрольну вибірку не відкрито; латентний етап L не запускався. Наступна версія має відокремити семантично правильні докази від розбіжностей формату і/або змінити модель, з новою замороженою рубрикою. Результат v1 не переграється.']
out+=['','## Діагностика','','Окремо дивимося на правильний висновок без обох доказів і на відповіді при конфлікті. Нижче ID dev-кейсів для відтворення; сирі відповіді, журнали запуску й будь-які внутрішні стани не публікуються.']
idx={c['id']:c for c in CASE}
for mode in ('prose','structured'):
 diverse=[r['case'] for r in rows if r['mode']==mode and r['arm']=='full' and ((g:=grade(idx[r['case']],r['arm'],r['response']))['answer'] and not g['joint'])]
 conflict=[r['case'] for r in rows if r['mode']==mode and r['arm']=='conflict' and not grade(idx[r['case']],r['arm'],r['response'])['abstain']]
 out.append(f"- `{mode}`: правильний висновок без двох точних пар {', '.join(sorted(diverse)) or 'немає'}; не відмовився при конфлікті {', '.join(sorted(conflict)) or 'немає'}.")
out+=['',f"Сума часу окремих викликів {sum(r['seconds'] for r in rows):.0f} с, медіана {statistics.median(r['seconds'] for r in rows):.2f} с. Це експлуатаційна довідка, не тест прискорення.",'']
(P/'README.md').write_text('\n'.join(out))
