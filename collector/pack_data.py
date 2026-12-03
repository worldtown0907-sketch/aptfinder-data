# apt_dist.db → 암호화한 배포 자료 apt_data.bin (gzip JSON + AES-256-GCM)
# 키: 환경 변수 APT_DATA_KEY 또는 _비밀\apt_data_key.txt
import os, sys, json, gzip, sqlite3, base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def key():
    k = os.environ.get('APT_DATA_KEY') or open(os.path.join(ROOT, '_비밀', 'apt_data_key.txt')).read()
    return base64.b64decode(k.strip().lstrip(chr(0xFEFF)))


def pack(db, out):
    c = sqlite3.connect(db)
    cur = c.execute('SELECT * FROM apt'); cols = [d[0] for d in cur.description]
    rows = [list(r) for r in cur.fetchall()]
    meta = dict(c.execute('SELECT k, v FROM meta').fetchall())
    raw = gzip.compress(json.dumps({'meta': meta, 'cols': cols, 'rows': rows}, ensure_ascii=False, separators=(',', ':')).encode(), 9)
    nonce = os.urandom(12)
    open(out, 'wb').write(b'APT1' + nonce + AESGCM(key()).encrypt(nonce, raw, b'APT1'))
    return len(rows), meta.get('asof')


if __name__ == '__main__':
    db = os.path.join(ROOT, 'data', 'apt_dist.db'); out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data', 'apt_data.bin')
    n, asof = pack(db, out); print(f'암호화 자료 {n}개 단지 {asof} → {out} ({os.path.getsize(out) // 1024} KB)')
