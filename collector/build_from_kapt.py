# K-apt 「관리비공개의무단지 기본정보」 엑셀 → 프로그램용 자료(apt_dist.db)
# 사용: python -I -X utf8 build_from_kapt.py ..\data\kapt_download\kapt_basic_20261127.xlsx
import os, sys, re, sqlite3, warnings
import openpyxl
warnings.filterwarnings('ignore')
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DST = os.path.join(ROOT, 'data', 'apt_dist.db'); os.makedirs(os.path.dirname(DST), exist_ok=True)
SRC = sys.argv[1]
asof = re.search(r'(\d{8})', os.path.basename(SRC)).group(1); asof = f'{asof[:4]}-{asof[4:6]}-{asof[6:]}'


def num(v):
    try: return int(float(str(v).replace(',', '')))
    except Exception: return None


def tel(v):
    s = re.sub(r'\D', '', str(v or ''))
    if not s: return ''
    if s.startswith('02') and len(s) in (9, 10): return f'02-{s[2:-4]}-{s[-4:]}'
    if len(s) in (10, 11): return f'{s[:3]}-{s[3:-4]}-{s[-4:]}'
    if len(s) == 8: return f'{s[:4]}-{s[4:]}'
    return s


def t(v):
    v = '' if v is None else str(v).strip()
    return '' if v in ('-', 'null', 'None') else v


COLS = ['code', 'name', 'sido', 'sigungu', 'dong', 'addr', 'road', 'kind', 'sale', 'heat', 'households', 'dongs', 'usedate', 'year', 'topfloor',
        'builder', 'mgr', 'mgr_company', 'mgr_cnt', 'sec', 'sec_company', 'clean', 'clean_company', 'disinf', 'disinf_company', 'disinf_cnt',
        'elev_mgr', 'elev_cnt', 'cctv', 'park', 'tel', 'fax', 'hall', 'wsupply', 'office_addr', 'fetched']
INT = {'households', 'dongs', 'year', 'topfloor', 'mgr_cnt', 'disinf_cnt', 'elev_cnt', 'cctv', 'park'}

wb = openpyxl.load_workbook(SRC, read_only=True); ws = wb.worksheets[0]; ws.reset_dimensions()
rows = ws.iter_rows(values_only=True)
next(rows); head = [t(h) for h in next(rows)]
ix = {h: i for i, h in enumerate(head)}
g = lambda r, h: r[ix[h]] if h in ix and ix[h] < len(r) else None
ELEV = [h for h in head if h.startswith('승강기(')]

if os.path.exists(DST): os.remove(DST)
d = sqlite3.connect(DST)
d.execute(f'CREATE TABLE apt ({", ".join(c + (" INTEGER" if c in INT else " TEXT") for c in COLS)}, PRIMARY KEY(code))')
d.execute('CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT)')
n = 0
for r in rows:
    code = t(g(r, '단지코드'))
    if not code: continue
    ud = re.sub(r'\D', '', t(g(r, '사용승인일')))
    dong = ' '.join(x for x in (t(g(r, '읍면')), t(g(r, '동리'))) if x)
    rec = [code, t(g(r, '단지명')), t(g(r, '시도')), t(g(r, '시군구')), dong, t(g(r, '법정동주소')), t(g(r, '도로명주소')), t(g(r, '단지분류')),
           t(g(r, '분양형태')), t(g(r, '난방방식')), num(g(r, '세대수')), num(g(r, '동수')),
           f'{ud[:4]}-{ud[4:6]}-{ud[6:8]}' if len(ud) == 8 else ud, num(ud[:4]) if len(ud) >= 4 else None, num(g(r, '최고층수')),
           t(g(r, '시공사')), t(g(r, '관리방식')), t(g(r, '주택관리업자')), num(g(r, '일반관리-인원')),
           t(g(r, '경비관리-관리방식')), t(g(r, '경비관리-계약업체')), t(g(r, '청소관리-관리방식')), t(g(r, '청소관리-계약업체')),
           t(g(r, '소독관리-관리방식')), t(g(r, '소독관리-계약업체')), num(g(r, '연간소독횟수')),
           t(g(r, '승강기관리-관리방식')), sum(num(g(r, h)) or 0 for h in ELEV), num(g(r, 'CCTV대수')), num(g(r, '총주차대수')),
           tel(g(r, '관리사무소 연락처')), tel(g(r, '관리사무소 팩스')), t(g(r, '복도유형')), t(g(r, '급수방식')), t(g(r, '관리사무소 주소')), asof]
    d.execute(f'INSERT OR REPLACE INTO apt VALUES ({",".join("?" * len(COLS))})', rec); n += 1
d.execute("INSERT INTO meta VALUES ('asof', ?)", (asof,)); d.execute("INSERT INTO meta VALUES ('source', ?)", (os.path.basename(SRC),))
for c in ('sido', 'sigungu', 'households', 'year'): d.execute(f'CREATE INDEX ix_{c} ON apt({c})')
d.commit(); d.execute('VACUUM')
tc = d.execute("SELECT COUNT(*) FROM apt WHERE tel<>''").fetchone()[0]
print(f'단지 {n}개 (전화 있는 단지 {tc}개) 기준일 {asof} → {os.path.getsize(DST) // 1024} KB')
