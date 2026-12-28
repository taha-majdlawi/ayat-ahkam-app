"""توليد صور التطبيق والمتجر من المصادر في design/.

    py -3.12 tools/make_images.py

يستعمل Chrome بلا واجهة لرسم النصّ العربي (تشكيل الحروف واتجاهها)، وPillow للباقي.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / 'app/assets/images'
FONTS = (ROOT / 'app/assets/fonts').as_uri()
OUT = ROOT / '_work/img'
OUT.mkdir(parents=True, exist_ok=True)
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'

CSS = f'''<meta charset=utf-8><style>
@font-face{{font-family:Amiri;font-weight:700;src:url("{FONTS}/Amiri-Bold.ttf")}}
@font-face{{font-family:Tajawal;font-weight:700;src:url("{FONTS}/Tajawal-Bold.ttf")}}
@font-face{{font-family:Tajawal;font-weight:500;src:url("{FONTS}/Tajawal-Medium.ttf")}}
*{{margin:0;box-sizing:border-box}} html,body{{overflow:hidden;width:100%;height:100%}} body{{position:relative}}
div{{direction:rtl}}
div,img{{position:absolute}} .c{{left:0;right:0;text-align:center;white-space:nowrap}}</style>'''


def render(name, w, h, body):
    page = OUT / f'{name}.html'
    page.write_text(CSS + body, encoding='utf-8')
    png = OUT / f'{name}.png'
    # لكل عملية ملفّ مستخدم مستقلّ حتى تعمل معاً
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars',
                    '--allow-file-access-from-files', '--force-device-scale-factor=1',
                    '--default-background-color=00000000', f'--user-data-dir={OUT / ("p_" + name)}',
                    f'--window-size={w},{h}', f'--screenshot={png}', page.as_uri()],
                   check=True, capture_output=True, timeout=90)
    return Image.open(png).convert('RGBA').crop((0, 0, w, h))


# ── الأيقونة: الأصل فيه «ايآت» بدل «آيات»؛ نمحو السطر ونعيد كتابته ──
src = Image.open(ROOT / 'design/icon-original.jpeg').convert('RGB')
a = np.asarray(src).astype(float)
y0, y1, x0, x1 = 1682, 1912, 440, 1615
left = a[y0:y1, x0 - 24:x0].mean(1, keepdims=True)
right = a[y0:y1, x1:x1 + 24].mean(1, keepdims=True)
t = np.linspace(0, 1, x1 - x0)[None, :, None]
a[y0:y1, x0:x1] = left * (1 - t) + right * t
blank = Image.fromarray(a.clip(0, 255).astype('uint8'))

# الزوايا البيضاء ← امتداد مموّه من الصورة نفسها (المتجران يقصّان الزوايا بأنفسهما)
S = 2048
ext = blank.crop((150, 150, S - 150, S - 150)).resize((S, S)).filter(ImageFilter.GaussianBlur(40))
mask = Image.new('L', (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle((14, 14, S - 15, S - 15), 420, fill=255)
base = ext.copy()
base.paste(blank, (0, 0), mask.filter(ImageFilter.GaussianBlur(7)))
base.save(OUT / 'base.png')
base_uri = (OUT / 'base.png').as_uri()

icon_html = (f'<img src="{base_uri}" style="left:0;top:0">'
             '<div class=c style="top:1650px;font:700 190px/290px Amiri;color:#f7e6c4;'
             'text-shadow:0 5px 10px #0009">تفسير آيات الأحكام</div>')


def gold(size, line):
    return (f'font:700 {size}px/{line}px Amiri;color:#e3c566;text-shadow:0 3px 10px #000b')


intro_uri = (ROOT / 'design/intro-original.jpg').as_uri()
base_bg = f'<img src="{base_uri}" style="'
jobs = {
    'icon': (S, S, icon_html),
    'intro': (850, 1590, f'<img src="{intro_uri}" style="left:0;top:0">'
              '<div style="left:0;width:850px;top:1212px;height:140px;background:#fefcef"></div>'
              '<div class=c style="top:1196px;font:700 104px/160px Amiri;color:#56454f">تفسير آيات الأحكام</div>'),
    'feature': (1024, 500, base_bg + 'left:0;top:0;width:1024px;height:1024px;margin-top:-300px;filter:blur(30px) brightness(.55);transform:scale(1.2)">'
                + base_bg + 'left:50px;top:55px;width:390px;height:390px;border-radius:74px;box-shadow:0 10px 40px #000a">'
                '<div style="left:460px;width:530px;top:95px;text-align:center;' + gold(82, 125) + '">آيات الأحكام</div>'
                '<div style="left:460px;width:530px;top:215px;text-align:center;font:700 34px/50px Amiri;color:#f7f3e8">تفسير وبيان</div>'
                '<div style="left:625px;width:200px;top:282px;height:2px;background:linear-gradient(90deg,#0000,#c9a227,#0000)"></div>'
                '<div style="left:460px;width:530px;top:304px;text-align:center;font:700 27px/40px Tajawal;color:#fff">الشيخ الدكتور عدنان بن عوض الرشيدي</div>'
                '<div style="left:460px;width:530px;top:348px;text-align:center;font:500 20px/32px Tajawal;color:#fffc">استمع والنصّ يتتبّع الصوت فقرةً بفقرة</div>'),
}
with ThreadPoolExecutor(3) as pool:
    res = dict(zip(jobs, pool.map(lambda k: render(k, *jobs[k]), jobs)))

icon = res['icon'].convert('RGB')
icon.resize((1024, 1024), Image.LANCZOS).save(IMG / 'icon_square.png')
(ROOT / 'store').mkdir(exist_ok=True)
icon.resize((512, 512), Image.LANCZOS).save(ROOT / 'store/icon-512.png')
res['feature'].convert('RGB').save(ROOT / 'store/feature-1024x500.png')
res['intro'].convert('RGB').save(IMG / 'intro.jpg', quality=92)

# الأيقونة التكيّفية: النظام يُظهر الثلثين الأوسطين ويقصّهما دائرةً أحياناً،
# فنصغّر الرسم إلى ٦٢٪ ونمدّ أطرافه بنسخة مموّهة كي لا يُقصّ الميزان ولا الاسم.
A, inner = 1024, 640
fg = icon.resize((A, A)).filter(ImageFilter.GaussianBlur(60))
m = Image.new('L', (inner, inner), 0)
ImageDraw.Draw(m).rounded_rectangle((26, 26, inner - 27, inner - 27), 120, fill=255)
fg.paste(icon.resize((inner, inner), Image.LANCZOS), ((A - inner) // 2,) * 2,
         m.filter(ImageFilter.GaussianBlur(13)))
fg.save(IMG / 'icon_foreground.png')

# غلاف الإشعار: معتّم ليُقرأ العنوان فوقه
Image.eval(icon.resize((1024, 1024), Image.LANCZOS), lambda v: int(v * .5)).save(
    IMG / 'artwork.jpg', quality=88)

# خلفية الشاشات: الصورة القديمة تحمل عنوان السلسلة السابقة؛ نمحو الذهبي وظلّه
bg = Image.open(ROOT / 'design/splash_bg-original.jpg').convert('RGB')
b = np.asarray(bg).astype(float)
hole = np.zeros(b.shape[:2], bool)
hole[412:842, 268:850] = True
hole[1000:1285, 240:840] = True
W = 8
small = b[: b.shape[0] // W * W, : b.shape[1] // W * W].reshape(
    b.shape[0] // W, W, b.shape[1] // W, W, 3).mean((1, 3))
h = hole[::W, ::W][: small.shape[0], : small.shape[1]]
small[h] = small[~h].mean(0)
for _ in range(4000):  # انتشار حراري من حوافّ الفراغ إلى داخله
    avg = (np.roll(small, 1, 0) + np.roll(small, -1, 0) + np.roll(small, 1, 1) + np.roll(small, -1, 1)) / 4
    small[h] = avg[h]
fill = Image.fromarray(small.clip(0, 255).astype('uint8')).resize(bg.size, Image.BICUBIC)
soft = Image.fromarray((hole * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(22))
bg.paste(fill, (0, 0), soft)
bg.crop((0, 18, 1050, 1588)).save(IMG / 'splash_bg.jpg', quality=88)
print('تمّ توليد الصور')
