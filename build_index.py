#!/usr/bin/env python3
"""يبني فهرس البحث الموحد لجنة القرءان من ملفات الموقع نفسها.
Outputs (data/): core.json · quran.json · hadith.json
"""
import os, re, json, gzip, io, collections, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '/workspace/jannat'
OUT = sys.argv[2] if len(sys.argv) > 2 else '/workspace/jannat-search/data'
os.makedirs(OUT, exist_ok=True)

TAG = re.compile(r'<script.*?</script>|<style.*?</style>|<!--.*?-->', re.S | re.I)
TAGS = re.compile(r'<[^>]+>')
WS = re.compile(r'\s+')

SECTIONS = {
    'quran': 'القرآن الكريم', 'surah': 'القرآن الكريم', 'tafsir': 'التفسير', 'tafsir-saadi': 'التفسير',
    'hadith': 'الحديث الشريف', 'nawawi': 'الحديث الشريف', 'adhkar': 'الأذكار', 'ad3iya': 'الأدعية',
    'duaa': 'الأدعية', 'asma': 'أسماء الله الحسنى', 'asmaa': 'أسماء الله الحسنى', 'asbab': 'أسباب النزول',
    'qaall': 'أسئلة وأجوبة', 'fatawa': 'فتاوى', 'fatwa': 'فتاوى', 'ulama': 'العلماء', 'maktaba': 'المكتبة',
    'books': 'المكتبة', 'm3jam': 'معجم غريب القرآن', 'alam': 'أعلام وأماكن', 'ma3alim': 'أعلام وأماكن',
    'map': 'أعلام وأماكن', 'qurra': 'القرّاء', 'radio': 'إذاعة القرآن', 'articles': 'مقالات',
    'maqalat': 'مقالات', 'fiqh': 'الفقه', 'tajweed': 'التجويد', 'qiraat': 'القراءات', 'seera': 'السيرة',
    'seerah': 'السيرة', 'sira': 'السيرة', 'qasas': 'قصص الأنبياء', 'rijal': 'رجال حول الرسول',
    'kids': 'ركن الأطفال', 'manasik': 'المناسك', 'wasaya': 'الوصايا', 'usra': 'الأسرة', 'usra-tools': 'أدوات الأسرة',
    'usra-masar': 'الأسرة', 'usra-help': 'الأسرة', 'balad': 'البلدان', 'lugha': 'اللغة', 'muhtadi': 'المهتدون',
    'ulum': 'العلوم', 'salahayat': 'آيات مختارة', 'sites': 'مواقع مفيدة', 'apps': 'تطبيقاتي',
    'mawsu': 'الموسوعة', 'ayah-week': 'آية الأسبوع', 'khaled': 'دليل الكاتب', 'khaled-mohamed-khaled': 'دليل الكاتب',
    'problems': 'مشكلات وحلول', 'charity': 'الصدقة', 'hifz': 'خطة الحفظ', 'khatma': 'الختمة', 'ramadan': 'رمضان',
    'taqweem': 'التقويم', 'zakat': 'الزكاة', 'irth': 'الميراث', 'mawarith': 'الميراث', 'prayer': 'الصلاة',
    'prayer-times': 'مواقيت الصلاة', 'qibla': 'القبلة', 'tasbih': 'التسبيح', 'tasbeeh': 'التسبيح',
    'adawat': 'أدوات', 'tadabbur': 'تدبر', 'muraja3a': 'المراجعة', 'durus': 'دروس', 'learn': 'تعلّم',
    'moallem': 'المعلم', 'atlas': 'الأطلس', 'heritage': 'التراث', 'downloads': 'تنزيلات',
    'about': 'عن الموقع', 'contact': 'اتصل بنا', 'privacy': 'الخصوصية', 'terms': 'الشروط',
    'copyright': 'الحقوق', 'rights': 'المصادر والحقوق', 'rights-new': 'المصادر والحقوق', 'status': 'الحالة',
    'favorites': 'المفضلة', 'sections': 'الأقسام', 'index': 'الفهرس', 'cards': 'بطاقات',
    'eshtaghal-min-elbait': 'اشتغل من البيت', 'mashro3ak': 'مشروعك', 'rawafed': 'روافد', 'shuyukh': 'الموسوعة',
    'trans': 'الترجمات', 'langs': 'اللغات', 'v4': 'الموقع', 'app': 'التطبيق', 'tools': 'أدوات',
}

def page_text(p):
    try:
        h = open(p, encoding='utf-8', errors='replace').read()
    except OSError:
        return '', ''
    m = re.search(r'<title[^>]*>(.*?)</title>', h, re.S | re.I)
    title = WS.sub(' ', TAGS.sub(' ', m.group(1))).strip() if m else ''
    mm = re.search(r'<main[^>]*>(.*?)</main>', h, re.S | re.I)
    body = mm.group(1) if mm else h
    body = TAG.sub(' ', body)
    body = WS.sub(' ', TAGS.sub(' ', body)).strip()
    return title, body

def url_of(p):
    rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
    if rel.endswith('/index.html'):
        rel = rel[:-len('index.html')]
    if rel == 'index.html':
        rel = ''
    return '/' + rel

def clean_title(t):
    t = re.sub(r'\s*[|—–-]\s*جَنَّةُ?\s*القُرءَانِ?\s*$', '', t)
    t = re.sub(r'\s*[|—–-]\s*جنة القرءان\s*$', '', t)
    return t.strip()

names_all = json.load(open(os.path.join(ROOT, 'search-index.json')))['surahs']
# ---------- core: pages ----------
live = set()
import glob
for sm in glob.glob('/tmp/live-sitemap*.xml') + glob.glob('/tmp/live-sitemap.xml'):
    if not os.path.exists(sm):
        continue
    for u in re.findall(r'<loc>(.*?)</loc>', open(sm, encoding='utf-8').read()):
        live.add(u.replace('https://samisaleh875-ai.github.io', '').rstrip('/') or '/')

items = []
seen = set()
for root, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ('node_modules',)]
    for f in files:
        if not f.endswith('.html'):
            continue
        p = os.path.join(root, f)
        u = url_of(p)
        if u in seen:
            continue
        seen.add(u)
        if live and u not in live:
            continue
        title, body = page_text(p)
        title = clean_title(title)
        if not title:
            continue
        # اختيار مقطع نظيف: تجاهل الترويسة والتكرار واسم الموقع
        segs = [x.strip() for x in re.split(r'[·|•‹›]', body) if x.strip()]
        keep = [x for x in segs if len(x) > 30 and title not in x and 'جنة القرءان' not in x and 'جَنَّة' not in x]
        if keep:
            body = max(keep[:6], key=len)
        else:
            body = body
        seg = u.strip('/').split('/')[0] if u.strip('/') else ''
        if seg.endswith('.html'):
            seg = ''
        if u.startswith('/en'):
            name = 'English'
        else:
            name = SECTIONS.get(seg, 'صفحات الموقع' if not seg else seg)
        items.append([name, title[:110], u, body[:70]])

# ضمان وجود صفحات السور الـ114 حتى لو مش في خريطة الموقع
have = set(x[2] for x in items)
for i, nm in enumerate(names_all, 1):
    u = '/quran/%d.html' % i
    if u not in have:
        items.append(['القرآن الكريم', 'سورة ' + nm, u, ''])
items.sort(key=lambda x: (x[0], x[1]))
secs = collections.Counter(x[0] for x in items)
core = {'v': 1, 'items': items}
print('core pages:', len(items), 'sections:', len(secs))
for k, v in secs.most_common():
    print(f'   {k:22s} {v}')

# ---------- quran ----------
q = json.load(open(os.path.join(ROOT, 'search-quran.json')))
by_surah = collections.defaultdict(list)
for s, a, t in q['ayat']:
    by_surah[s].append([a, t])
surahs = []
for s in range(1, 115):
    surahs.append([by_surah[s][0][1] if False else '', by_surah[s]])
names = json.load(open(os.path.join(ROOT, 'search-index.json')))['surahs']
quran = {'v': 1, 'names': names, 'surahs': [[i + 1, [a[1] for a in by_surah[i + 1]]] for i in range(114)]}
print('quran ayahs:', sum(len(x[1]) for x in quran['surahs']))

# ---------- hadith ----------
h = json.load(open(os.path.join(ROOT, 'hadith/index.json')))
books = []
bidx = {}
hitems = []
for x in h:
    b = x['b']
    if b not in bidx:
        bidx[b] = len(books)
        books.append(b)
    hitems.append([bidx[b], x['n'], x['u'], x['s']])
hadith = {'v': 1, 'books': books, 'items': hitems}
print('hadith:', len(hitems), 'books:', len(books))

def dump(name, obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()
    b = io.BytesIO()
    with gzip.GzipFile(fileobj=b, mode='wb', compresslevel=9, mtime=0) as f:
        f.write(raw)
    open(os.path.join(OUT, name), 'wb').write(raw)
    print(f'{name:14s} raw {len(raw)/1024:8.0f} KB   gz {len(b.getvalue())/1024:7.0f} KB')

dump('core.json', core)
dump('quran.json', quran)
dump('hadith.json', hadith)
