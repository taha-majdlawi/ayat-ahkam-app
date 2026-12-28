"""بناء النصوص المتزامنة من التفريغ الخام وملفات التصحيح، والتحقّق منها.

    py -3.12 tools/build_texts.py

المدخل:  transcripts/epNN.raw.json (التفريغ) + edits/epNN.txt (التصحيح والفقرات)
المخرج:  episodes.json · sync/ · text/ · word/ + نسخها داخل app/assets/data

صيغة ملف التصحيح، سطر لكل مقطع من التفريغ (ما لم يُذكر يبقى كما هو):
    *12          المقطع ١٢ يبدأ فقرة جديدة
    12|نصّ       استبدال نصّ المقطع
    12~          لا فاصلة بعده     12.  12:  12؟   علامة الترقيم بعده
    12|          (فارغ) حذف المقطع
وقت الفقرة هو بداية مقطعها الأول، فالتصحيح لا يمسّ المزامنة.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Pt

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parent.parent
SERIES = 'تفسير آيات الأحكام'
LINE = re.compile(r'^(\*?)(\d+)([~.:؛؟]?)(?:\|(.*))?$')
AYAH = re.compile(r'﴿([^﴾]+)﴾')


def build(ep):
    raw = json.loads((ROOT / f'transcripts/{ep}.raw.json').read_text('utf-8'))
    segs = raw['segments']
    starts, marks, texts = {0}, {}, {}
    for n, line in enumerate((ROOT / f'edits/{ep}.txt').read_text('utf-8').splitlines(), 1):
        if not line.strip():
            continue
        m = LINE.match(line.strip())
        assert m, f'{ep}: سطر غير مفهوم {n}: {line}'
        i = int(m[2])
        assert i < len(segs), f'{ep}: لا مقطع برقم {i}'
        assert i not in texts and i not in marks, f'{ep}: المقطع {i} مكرّر'
        if m[1]:
            starts.add(i)
        if m[3]:
            marks[i] = m[3]
        if m[4] is not None:
            texts[i] = m[4].strip()

    duration = round(float(subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
         str(ROOT / f'audio/{ep}.m4a')], capture_output=True, text=True, check=True).stdout), 1)

    order = sorted(starts)
    paragraphs = []
    for k, first in enumerate(order):
        last = order[k + 1] if k + 1 < len(order) else len(segs)
        parts = []
        for i in range(first, last):
            t = texts.get(i, segs[i]['text'].strip())
            if not t:
                continue
            if i in marks:
                t += '' if marks[i] == '~' else marks[i]
            elif i not in texts and t[-1] not in '.،؛:؟!':
                t += '،'
            parts.append(t)
        text = re.sub(r'\s+', ' ', ' '.join(parts)).strip()
        text = re.sub(r'[،؛~]$', '', text)
        if text[-1] not in '.؟!:':
            text += '.'
        paragraphs.append({
            'index': k + 1,
            'start': 0.0 if k == 0 else round(segs[first]['start'], 1),
            'end': duration,
            'text': text})
    for a, b in zip(paragraphs, paragraphs[1:]):
        a['end'] = b['start']
    return duration, paragraphs


def check(ep, duration, ps):
    assert ps[0]['start'] == 0 and ps[-1]['end'] == duration, ep
    for p in ps:
        w = f"{ep} فقرة {p['index']}"
        length = p['end'] - p['start']
        assert length > 0, f'{w}: مدّة غير موجبة'
        if length > 75 or length < 5:
            print(f'  تنبيه {w}: {length:.0f} ث')
        t = p['text']
        assert t.count('﴿') == t.count('﴾') and t.count('«') == t.count('»'), f'{w}: أقواس'
        if re.search(r'[a-zA-Z~|]|[،؛]{2}|[.،]\s*[.،]', t):
            print(f'  تنبيه {w}: {t[:90]}')


def word(path, title, ps):
    doc = Document()
    doc.styles['Normal'].font.name = 'Traditional Arabic'
    for j, t in enumerate([title] + [p['text'] for p in ps]):
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER if j == 0 else WD_ALIGN_PARAGRAPH.LEFT
        par._p.get_or_add_pPr().append(OxmlElement('w:bidi'))
        run = par.add_run(t)
        run.font.size = Pt(20 if j == 0 else 15)
        run.bold = j == 0
        rpr = run._r.get_or_add_rPr()
        rpr.append(OxmlElement('w:rtl'))
        rpr.get_or_add_rFonts().set(
            '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}cs', 'Traditional Arabic')
    doc.save(path)


data = ROOT / 'app/assets/data'
for d in ('sync', 'text', 'word'):
    (ROOT / d).mkdir(exist_ok=True)
episodes, ayat, refs, missing = [], set(), 0, []
for f in sorted((ROOT / 'edits').glob('ep*.txt')):
    ep, number = f.stem, int(f.stem[2:])
    duration, ps = build(ep)
    check(ep, duration, ps)
    title = f'{SERIES} – الحلقة {number}'
    head = {'id': ep, 'number': number, 'title': title}
    (ROOT / f'sync/{ep}.json').write_text(json.dumps(
        {**head, 'audio': f'audio/{ep}.m4a', 'duration': duration, 'paragraphs': ps},
        ensure_ascii=False, indent=2), 'utf-8')
    (ROOT / f'text/{ep}.txt').write_text(
        '\n\n'.join([title] + [p['text'] for p in ps]) + '\n', 'utf-8')
    word(ROOT / f'word/{ep}.docx', title, ps)
    episodes.append({**head, 'duration': duration, 'audio': f'audio/{ep}.m4a',
                     'text': f'text/{ep}.txt', 'word': f'word/{ep}.docx',
                     'sync': f'sync/{ep}.json', 'paragraphCount': len(ps)})
    for p in ps:
        for m in re.finditer(r'﴿([^﴾]+)﴾(\s*\[([^:\]]+):\s*(\d+)[^\]]*\])?', p['text']):
            if m[2]:
                ayat.add((m[3], int(m[4])))
                refs += 1
            else:
                missing.append(f"{ep}/{p['index']}: {m[1][:50]}")
    print(f'{ep}: {len(ps)} فقرة · {duration} ث')
(ROOT / 'episodes.json').write_text(json.dumps({
    'series': SERIES, 'source': 'إذاعة القرآن الكريم - دولة الكويت', 'language': 'ar',
    'episodeCount': len(episodes), 'episodes': episodes}, ensure_ascii=False, indent=2), 'utf-8')

for d in ('sync', 'text'):
    shutil.rmtree(data / d, ignore_errors=True)
    shutil.copytree(ROOT / d, data / d)
shutil.copy(ROOT / 'episodes.json', data / 'episodes.json')
print(f'آيات مميّزة: {len(ayat)} · مواضع: {refs} · بلا إحالة: {len(missing)}')
print('\n'.join(missing))
