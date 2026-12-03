# K-apt 자료실 「관리비공개의무단지 기본정보」 최신 엑셀 자동으로 찾아 내려받기
# 사용: python -X utf8 get_kapt_file.py [저장폴더]   → 받은 파일 경로를 마지막 줄에 출력
import re, sys, os, http.cookiejar, urllib.request, urllib.parse
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'kapt_download')
os.makedirs(OUT, exist_ok=True)
BASE = 'https://www.k-apt.go.kr'; LIST = BASE + '/web/board/webReference/boardList.do'
cj = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)')]
html = op.open(LIST, timeout=60).read().decode('utf-8', 'replace')
tok = re.search(r'name="_csrf" content="([^"]+)"', html).group(1)
post = lambda url, d: op.open(urllib.request.Request(url, data=urllib.parse.urlencode(d).encode(), headers={'Referer': LIST}), timeout=180)
lst = post(BASE + '/web/board/webReference/boardListAjax.do', {'scode': '01', 'boardType': '03', 'pageNo': 1, 'stype': '', 'keyword': '', '_csrf': tok}).read().decode('utf-8', 'replace')
m = re.search(r"기본정보\((\d{4})\.(\d\d)\.(\d\d)\.?\).{0,600}?fileDown\('(\d+)','(\d+)','(\d+)'\)", lst, re.S)
if not m: sys.exit('최신 글을 찾지 못함 (K-apt 화면이 바뀌었을 수 있음)')
y, mo, d, seq, bt, fseq = m.groups(); day = y + mo + d
path = os.path.join(OUT, f'kapt_basic_{day}.xlsx')
if not os.path.exists(path):
    body = post(f'{BASE}/board/getFileDownload.do?seq={seq}&boardType={bt}', {'_csrf': tok, 'fileNum': fseq}).read()
    if body[:2] != b'PK': sys.exit('엑셀 파일이 아님 (받기 실패)')
    open(path, 'wb').write(body)
print(f'최신판 {day} ({os.path.getsize(path) // 1024} KB)')
print(path)
