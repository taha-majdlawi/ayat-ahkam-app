"""تفريغ الحلقات محلياً بـ faster-whisper مع طوابع زمنية لكل كلمة.

    py -3.12 tools/transcribe.py [ep01 ep02 …]

المدخل: _work/epNN.wav (16kHz مونو) — المخرج: transcripts/epNN.raw.json
يتخطّى ما فُرّغ من قبل، فإعادة تشغيله بعد انقطاع تُكمل ما بقي.
"""
import io
import json
import os
import sys
import time

# torch يحمل مكتبات CUDA التي يحتاجها ctranslate2 على ويندوز
import torch  # noqa: F401

os.add_dll_directory(os.path.join(os.path.dirname(torch.__file__), 'lib'))
from faster_whisper import WhisperModel  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

PROMPT = ('بسم الله الرحمن الرحيم، الحمد لله رب العالمين. حيّاكم الله أيها الإخوة والأخوات '
          'المستمعون عبر أثير إذاعة القرآن الكريم من دولة الكويت، في برنامج «تفسير آيات الأحكام». '
          'قال الله تعالى، وقال النبي صلى الله عليه وسلم.')

eps = sys.argv[1:] or sorted(f[:4] for f in os.listdir('_work') if f.endswith('.wav'))
model = WhisperModel('large-v3', device='cuda', compute_type='int8_float16')

for ep in eps:
    out = f'transcripts/{ep}.raw.json'
    if os.path.exists(out):
        continue
    t = time.time()
    segments, info = model.transcribe(
        f'_work/{ep}.wav', language='ar', beam_size=5, word_timestamps=True,
        initial_prompt=PROMPT, condition_on_previous_text=False,
        vad_filter=True, vad_parameters={'min_silence_duration_ms': 700})
    data = [{'start': round(s.start, 2), 'end': round(s.end, 2), 'text': s.text.strip(),
             'logprob': round(s.avg_logprob, 3),
             'words': [[round(w.start, 2), round(w.end, 2), w.word, round(w.probability, 2)]
                       for w in s.words or []]}
            for s in segments]
    with io.open(out + '.tmp', 'w', encoding='utf-8') as f:
        json.dump({'id': ep, 'duration': info.duration, 'segments': data}, f, ensure_ascii=False)
    os.replace(out + '.tmp', out)
    print(f'{ep}: {len(data)} مقطع في {time.time() - t:.0f} ث', flush=True)
