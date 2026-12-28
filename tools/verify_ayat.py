"""مطابقة كل آية في النصوص بنصّ المصحف (واجهة quran.com العامة).

    py -3.12 tools/verify_ayat.py

يفحص كل ما بين ﴿﴾ في sync/: ما له إحالة يُطابَق بآيته (الحروف ثم التشكيل)،
وما لا إحالة له يجب أن يكون جزءاً من آية محالة في الحلقة نفسها.
"""
import json
import re
import sys
import time
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parent.parent
dart = (ROOT / 'app/lib/models/ayah.dart').read_text('utf-8')
NAMES = re.findall(r"'([^']+)'", dart[dart.index('surahNames = ['):dart.index('];')])
assert len(NAMES) == 114
PAT = re.compile(r'﴿([^﴾]+)﴾(?:\s*\[([^:\]]+):\s*(\d+)(?:-(\d+))?\])?')


def letters(s):
    s = re.sub('[\u064B-\u065F\u0670\u06D6-\u06ED\u0640*]', '', s)
    return ' '.join(re.sub('[أإآٱ]', 'ا', s).split())


def voweled(s):
    s = unicodedata.normalize('NFC', s)
    # نُسقط ما يختلف رسماً لا لفظاً: السكون والألف الخنجرية وعلامات الوقف
    s = re.sub('[\u0652\u0653\u0670\u06D6-\u06ED\u0640*]', '', s).replace('ٱ', 'ا')
    s = re.sub('\u064B(\u0651?)([اى])', '\\1\\2\u064B', s)
    s = ' '.join(unicodedata.normalize('NFC', s).split())
    # شدّة الإدغام أول الكلمة (مِن رَّبِّهِمْ) من ضبط التلاوة، لا يلتزمها الإملاء
    return re.sub('(^| )([ء-ي])([\u064B-\u0650]?)\u0651', r'\1\2\3', s)


CACHE = ROOT / '_work/mushaf.json'
cache = json.loads(CACHE.read_text('utf-8')) if CACHE.exists() else {}


def fetch(key):
    if key in cache:
        return key, cache[key]
    url = f'https://api.quran.com/api/v4/verses/by_key/{key}?fields=text_imlaei'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                cache[key] = json.load(r)['verse']['text_imlaei']
                return key, cache[key]
        except OSError:
            if attempt == 4:
                raise
            time.sleep(1 + attempt)


found = []
for f in sorted((ROOT / 'sync').glob('ep*.json')):
    for p in json.loads(f.read_text('utf-8'))['paragraphs']:
        for m in PAT.finditer(p['text']):
            keys = []
            if m[2]:
                s = NAMES.index(m[2]) + 1
                keys = [f'{s}:{a}' for a in range(int(m[3]), int(m[4] or m[3]) + 1)]
            found.append((f.stem, p['index'], m[1], keys))
with ThreadPoolExecutor(6) as pool:
    mushaf = dict(pool.map(fetch, sorted({k for x in found for k in x[3]})))
CACHE.parent.mkdir(exist_ok=True)
CACHE.write_text(json.dumps(mushaf, ensure_ascii=False), 'utf-8')

bad = 0
for ep, i, text, keys in found:
    pool_keys = keys or sorted({k for x in found if x[0] == ep for k in x[3]})
    source = [' '.join(mushaf[k] for k in keys)] if keys else [mushaf[k] for k in pool_keys]
    if not any(letters(text) in letters(s) for s in source):
        bad += 1
        print(f'✗ حروف {ep}/{i} {keys}: {text}\n    المصحف: {" ".join(source) if keys else "—"}')
    elif not any(voweled(text).rstrip('\u064B\u064C\u064D\u064E\u064F\u0650') in voweled(s) for s in source):
        bad += 1
        print(f'~ تشكيل {ep}/{i} {keys}: {text}\n    المصحف: {" ".join(source) if keys else "—"}')
print(f'فُحص {len(found)} موضعاً من {len(mushaf)} آية · للمراجعة: {bad}')
