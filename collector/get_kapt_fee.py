# K-apt 자료실 「관리비공개의무단지 관리비정보」 받기 → data\apt_fee.db (fee: 단지·월별 45개 항목)
# 사용: python -I -X utf8 get_kapt_fee.py [연도 ...]   (연도 없으면 최신판만, 예: 2023 2024 2025)
#       python -I -X utf8 get_kapt_fee.py auto       (최신판 + 지난 3년, 매달 자동 갱신용)
#   최신판 = 올해 1월~최근월. 지난 연도는 연도별 파일. 같은 달이 있으면 새로 받은 값으로 바꿈.
import re, os, sys, sqlite3, warnings, http.cookiejar, urllib.request, urllib.parse
from openpyxl import load_workbook
warnings.filterwarnings('ignore')
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DL = os.path.join(ROOT, 'data', 'kapt_fee'); os.makedirs(DL, exist_ok=True)
DB = os.path.join(ROOT, 'data', 'apt_fee.db')
BASE = 'https://www.k-apt.go.kr'; LIST = BASE + '/web/board/webReference/boardList.do'
years = [a for a in sys.argv[1:] if a.isdigit()]
AUTO = 'auto' in sys.argv

cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)')]
html = op.open(LIST, timeout=60).read().decode('utf-8', 'replace')
tok = re.search(r'name="_csrf" content="([^"]+)"', html).group(1)
post = lambda u, d: op.open(urllib.request.Request(u, data=urllib.parse.urlencode(d).encode(), headers={'Referer': LIST}), timeout=900)
lst = ''
for pg in (1, 2):
    lst += post(BASE + '/web/board/webReference/boardListAjax.do', {'scode': '03', 'boardType': '03', 'pageNo': pg, 'stype': '', 'keyword': '', '_csrf': tok}).read().decode('utf-8', 'replace')
items = re.findall(r"관리비정보\(([^)]+)\).{0,800}?fileDown\('(\d+)','(\d+)','(\d+)'\)", lst, re.S)
want = []
latest = next(((n, q, b, f) for n, q, b, f in items if re.fullmatch(r'\d{4}\.\d\d\.\d\d\.?', n)), None)
if AUTO and latest: years = [str(int(latest[0][:4]) - i) for i in (3, 2, 1)]
if latest and (AUTO or not years): want.append(('latest_' + re.sub(r'\D', '', latest[0]), *latest[1:]))
for name, seq, bt, fs in items:
    if name.rstrip('년') in years: want.append((name.rstrip('년'), seq, bt, fs))
if not want: sys.exit('받을 파일을 찾지 못함')

c = sqlite3.connect(DB)
for tag, seq, bt, fs in want:
    path = os.path.join(DL, f'kapt_fee_{tag}.xlsx')
    if not os.path.exists(path):
        body = post(f'{BASE}/board/getFileDownload.do?seq={seq}&boardType={bt}', {'_csrf': tok, 'fileNum': fs}).read()
        if body[:2] != b'PK': sys.exit(f'{tag}: 엑셀 파일이 아님')
        open(path, 'wb').write(body)
    ws = load_workbook(path, read_only=True).worksheets[0]; ws.reset_dimensions()
    rows = ws.iter_rows(values_only=True); next(rows); head = [str(h).strip() for h in next(rows)]
    n = len(head)
    c.execute('CREATE TABLE IF NOT EXISTS head(i INTEGER PRIMARY KEY, name TEXT)')
    c.executemany('INSERT OR REPLACE INTO head VALUES(?,?)', list(enumerate(head)))
    c.execute('CREATE TABLE IF NOT EXISTS fee(%s)' % ','.join(f'c{i}' for i in range(n)))
    c.execute('CREATE INDEX IF NOT EXISTS ix_fee ON fee(c4, c6)')

    def val(i, x):
        if i < 6: return x.strip() if isinstance(x, str) else x
        try: return float(x)
        except Exception: return None
    batch = [[val(i, x) for i, x in enumerate((list(r) + [None] * n)[:n])] for r in rows if r and r[4]]
    ms = sorted({b[6] for b in batch if b[6]})
    c.execute('DELETE FROM fee WHERE c6 BETWEEN ? AND ?', (ms[0], ms[-1]))
    c.executemany('INSERT INTO fee VALUES(%s)' % ','.join('?' * n), batch)
    c.execute('CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT)')
    if tag.startswith('latest_'): c.execute("INSERT OR REPLACE INTO meta VALUES('asof', ?)", (f'{tag[7:11]}-{tag[11:13]}-{tag[13:]}',))
    c.commit()
    print(f'{tag}: {len(batch):,}줄 {int(ms[0])}~{int(ms[-1])}')
print('끝', c.execute('SELECT MIN(c6), MAX(c6), COUNT(*) FROM fee').fetchone())
