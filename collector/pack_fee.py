# 관리비 요약 → 암호화한 배포 자료 apt_fee.bin (프로그램 「관리비 포함」 키에서만 보임)
#   apt_fee.db(get_kapt_fee.py) + apt_dist.db(세대수) → 단지별 올해 월평균·연간 용역비·장충금·연도별 세대당
#   계산은 make_fee_excel.py 와 같음 (공용관리비 0인 달 빼고 평균, 세대수 50 미만은 세대당 안 냄, 70% 미만 달 뺌)
# 사용: python -I -X utf8 pack_fee.py [출력 파일]
import os, sys, json, gzip, sqlite3
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE); import pack_data


def pack(out, fee_db=None, dist_db=None):
    c = sqlite3.connect(fee_db or os.path.join(ROOT, 'data', 'apt_fee.db'))
    c.execute(f"ATTACH '{dist_db or os.path.join(ROOT, 'data', 'apt_dist.db')}' AS d")
    asof = c.execute("SELECT v FROM meta WHERE k='asof'").fetchone()[0]
    H = {n: i for i, n in c.execute('SELECT i, name FROM head')}
    col = lambda n: f'c{H[n]}'
    TOTAL = col('공용관리비(합계)')
    year = int(asof[:4])
    cnt = dict(c.execute('SELECT CAST(c6 AS INT), COUNT(*) FROM fee WHERE c6 >= ? GROUP BY 1', (year * 100 + 1,)).fetchall())
    full = sorted(m for m in cnt if cnt[m] >= 0.7 * max(cnt.values()))
    m0, m1 = full[0], full[-1]
    hh = {k: v or 0 for k, v in c.execute('SELECT code, households FROM d.apt')}
    items = ['공용관리비(합계)', '개별사용료계', '청소비', '경비비', '소독비', '승강기유지비', '위탁관리수수료', '전기료(공용)', '장충금 월부과액', '잡수입 월수입금액']
    avg, nmon, ltr = {}, {}, {}
    for r in c.execute(f"SELECT c4, COUNT(*), {','.join(f'AVG({col(n)})' for n in items)} FROM fee WHERE c6 BETWEEN ? AND ? AND {TOTAL} > 0 GROUP BY c4", (m0, m1)):
        if r[0] in hh: avg[r[0]] = dict(zip(items, r[2:])); nmon[r[0]] = r[1]
    for k, v in c.execute(f"SELECT c4, {col('장충금 총적립금액')} FROM fee WHERE c6 BETWEEN ? AND ? AND {TOTAL} > 0 ORDER BY c6", (m0, m1)):
        if v: ltr[k] = v
    past = {}
    for k, y, a in c.execute(f'SELECT c4, CAST(c6 AS INT)/100, AVG({TOTAL}) FROM fee WHERE c6 < ? AND {TOTAL} > 0 GROUP BY 1, 2', (year * 100 + 1,)):
        past.setdefault(k, {})[y] = a
    years = sorted({y for v in past.values() for y in v})[-3:]

    per = lambda k, v: round(v / hh[k]) if hh[k] >= 50 and v else None
    yr = lambda k, n: round((avg[k][n] or 0) * 12) or None
    mo = lambda k, n: round(avg[k][n]) if avg[k][n] else None
    cols = ['code', 'fee_avg', 'fee_hh', 'ind_avg', 'clean_y', 'sec_y', 'disinf_y', 'elev_y', 'consign_y', 'elec_y',
            'ltr_month', 'ltr_total', 'ltr_hh', 'misc_y', 'nmon'] + [f'hh_{y}' for y in years] + ['yoy']
    rows = []
    for k in avg:
        cur = per(k, avg[k]['공용관리비(합계)'])
        ph = [per(k, past.get(k, {}).get(y)) for y in years]
        yoy = round((cur / ph[-1] - 1) * 1000) / 10 if cur and ph and ph[-1] else None
        rows.append([k, mo(k, '공용관리비(합계)'), cur, mo(k, '개별사용료계'), yr(k, '청소비'), yr(k, '경비비'), yr(k, '소독비'),
                     yr(k, '승강기유지비'), yr(k, '위탁관리수수료'), yr(k, '전기료(공용)'), mo(k, '장충금 월부과액'),
                     round(ltr[k]) if k in ltr else None, per(k, ltr.get(k)), yr(k, '잡수입 월수입금액'), nmon[k]] + ph + [yoy])
    meta = {'asof': asof, 'year': str(year), 'period': f'{year}년 {m0 % 100}~{m1 % 100}월', 'years': ','.join(map(str, years))}
    raw = gzip.compress(json.dumps({'meta': meta, 'cols': cols, 'rows': rows}, ensure_ascii=False, separators=(',', ':')).encode(), 9)
    nonce = os.urandom(12)
    open(out, 'wb').write(b'APF1' + nonce + AESGCM(pack_data.key()).encrypt(nonce, raw, b'APF1'))
    return len(rows), asof, meta['period']


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data', 'apt_fee.bin')
    n, asof, period = pack(out); print(f'관리비 자료 {n:,}개 단지 · {period} · 기준일 {asof} → {out} ({os.path.getsize(out) // 1024} KB)')
