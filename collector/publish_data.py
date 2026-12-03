# 새 자료 올릴 준비 (판매자용): K-apt 엑셀 → apt_dist.db → zip + 서명한 data.json
# 사용: python -I -X utf8 publish_data.py <K-apt 엑셀 경로> [--local]
#   결과: data\publish\apt_data_YYYYMMDD.zip, data\publish\data.json  → GitHub 저장소 aptfinder-data 의 릴리스에 두 파일을 올림
import os, sys, re, json, base64, hashlib, zipfile, subprocess, sqlite3
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives import hashes, serialization

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
OUT = os.environ.get('APT_OUT') or os.path.join(ROOT, 'data', 'publish'); os.makedirs(OUT, exist_ok=True)
REPO = 'https://github.com/worldtown0907-sketch/aptfinder-data/releases/download'
src = sys.argv[1]
subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(HERE, 'build_from_kapt.py'), src], check=True)
db = os.path.join(ROOT, 'data', 'apt_dist.db')
open(os.path.join(OUT, 'tag.txt'), 'w').write('')
c = sqlite3.connect(db); asof = c.execute("SELECT v FROM meta WHERE k='asof'").fetchone()[0]; cnt = c.execute('SELECT COUNT(*) FROM apt').fetchone()[0]; c.close()
tag = asof.replace('-', ''); zname = f'apt_data_{tag}.zip'; zpath = os.path.join(OUT, zname)
with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z: z.write(db, 'apt_dist.db')
sha = hashlib.sha256(open(zpath, 'rb').read()).hexdigest()
url = zpath if '--local' in sys.argv else f'{REPO}/data-{tag}/{zname}'
payload = '\n'.join(['aptfinder-data-1', asof, url, sha, str(cnt)]).encode()
keytxt = os.environ.get('APT_PRIVATE_KEY') or open(os.path.join(ROOT, '_비밀', 'apt_private_key.txt')).read()
k = serialization.load_der_private_key(base64.b64decode(keytxt.strip().lstrip(chr(0xFEFF))), None)
r, s = decode_dss_signature(k.sign(payload, ec.ECDSA(hashes.SHA256())))
sig = base64.urlsafe_b64encode(r.to_bytes(32, 'big') + s.to_bytes(32, 'big')).decode().rstrip('=')
json.dump({'asof': asof, 'url': url, 'sha256': sha, 'count': cnt, 'sig': sig}, open(os.path.join(OUT, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'준비 끝: {zname} ({os.path.getsize(zpath) // 1024} KB, {cnt}개 단지, 기준일 {asof}) + data.json')
print(f'GitHub 릴리스 태그: data-{tag}  (파일 2개 올리기)')
open(os.path.join(OUT, 'tag.txt'), 'w').write(f'data-{tag}')
