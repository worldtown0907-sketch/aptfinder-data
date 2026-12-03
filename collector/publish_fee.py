# 관리비 자료 올릴 준비 (판매자용·매달 자동): apt_fee.db → apt_fee_YYYYMMDD.bin + 서명한 fee.json
# 먼저: get_kapt_fee.py auto (관리비 받기), publish_data.py (단지 자료·릴리스 태그 tag.txt)
# 사용: python -I -X utf8 publish_fee.py [--local]
#   결과: <APT_OUT 또는 data\publish>\apt_fee_YYYYMMDD.bin, fee.json → publish_data.py 와 같은 릴리스에 올림
import os, sys, json, base64, hashlib
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives import hashes, serialization

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
OUT = os.environ.get('APT_OUT') or os.path.join(ROOT, 'data', 'publish'); os.makedirs(OUT, exist_ok=True)
REPO = 'https://github.com/worldtown0907-sketch/aptfinder-data/releases/download'
sys.path.insert(0, HERE); import pack_fee
rel = open(os.path.join(OUT, 'tag.txt')).read().strip()
if not rel: sys.exit('tag.txt 가 비었음: publish_data.py 를 먼저 돌리세요')
fpath = os.path.join(OUT, 'fee_tmp.bin')
cnt, asof, period = pack_fee.pack(fpath)
fname = f'apt_fee_{asof.replace("-", "")}.bin'; zpath = os.path.join(OUT, fname)
os.replace(fpath, zpath)
sha = hashlib.sha256(open(zpath, 'rb').read()).hexdigest()
url = zpath if '--local' in sys.argv else f'{REPO}/{rel}/{fname}'
payload = '\n'.join(['aptfinder-fee-1', asof, url, sha, str(cnt)]).encode()
keytxt = os.environ.get('APT_PRIVATE_KEY') or open(os.path.join(ROOT, '_비밀', 'apt_private_key.txt')).read()
k = serialization.load_der_private_key(base64.b64decode(keytxt.strip().lstrip(chr(0xFEFF))), None)
r, s = decode_dss_signature(k.sign(payload, ec.ECDSA(hashes.SHA256())))
sig = base64.urlsafe_b64encode(r.to_bytes(32, 'big') + s.to_bytes(32, 'big')).decode().rstrip('=')
json.dump({'asof': asof, 'url': url, 'sha256': sha, 'count': cnt, 'sig': sig}, open(os.path.join(OUT, 'fee.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'관리비 준비 끝: {fname} ({os.path.getsize(zpath) // 1024} KB, {cnt}개 단지, {period}, 기준일 {asof}) + fee.json → 릴리스 {rel}')
