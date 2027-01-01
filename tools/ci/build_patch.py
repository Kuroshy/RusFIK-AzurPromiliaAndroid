#!/usr/bin/env python3
"""Build Android patches (RU + EN) for RusFIK from KiboTL release zips.

Usage:
  python build_patch.py --base C:\\AzurPromiliaPatchBase --ru-zip ru.zip --en-zip en.zip --tag <releaseTag> --out <dir>

The base directory holds original game files needed for rebuilding:
  originals/pool_orig.r, originals/lang_orig.r, originals/statictext_orig.bundle,
  y9yul_template.r, base_info.json, fonts/font_*.bin.gz
"""
import argparse, os, sys, json, zipfile, struct, hashlib, gzip, tempfile, shutil, warnings
import gc
gc.disable()
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from Crypto.Util.strxor import strxor
import lz4.block
warnings.filterwarnings('ignore')
import UnityPy
UnityPy.config.FALLBACK_UNITY_VERSION = '2022.3.62f3'
from UnityPy.helpers import ArchiveStorageManager as asm
asm.UNITY3D_SIGNATURE = b'#$manjuuunity*!@'
UnityPy.set_assetbundle_decrypt_key(bytes.fromhex('7a346c32336268352333356826333231'))

KEY = bytes.fromhex('c622794f63860f3c6e18132e2f08892aff235ae89110595c1f1e3092c81cf297')
IV = bytes.fromhex('9774562a1898c9f71b4a3a0af29edfeb')
PHYS = 4120
UNITYCN_KEY = bytes.fromhex('7a346c32336268352333356826333231')
ATLAS_OFF, ATLAS_SIZE, ATLAS_CRC = 0, 4173006, 3009349413
ST_OFF, ST_SIZE, ST_CRC = 4200075, 82990, 2222320587
PACK_CRC = 2334095542
PACK_SIZE = 6314952


def log(*a):
    print(*a, flush=True)


def make_period(K):
    return b''.join(K[K[b]:] + K[:K[b]] for b in range(256))


def decrypt_mmap(path):
    with open(path, 'rb') as f:
        hdr = f.read(4120); body = f.read()
    K = unpad(AES.new(KEY, AES.MODE_CBC, IV).decrypt(hdr[8:4120]), 16)
    period = make_period(K); plen = len(period); pos = 4120 % plen
    mask = period[pos:] + period[:pos]
    out = bytearray(len(body)); bs = 1048576; mv = memoryview(body)
    for off in range(0, len(body), bs):
        part = bytes(mv[off:off + bs]); m = mask[:len(part)]
        out[off:off + len(part)] = strxor(part, m)
    return hdr, bytes(out)


def encrypt_mmap(hdr, body):
    K = unpad(AES.new(KEY, AES.MODE_CBC, IV).decrypt(hdr[8:4120]), 16)
    period = make_period(K); plen = len(period); pos = 4120 % plen
    mask = period[pos:] + period[:pos]
    out = bytearray(len(body)); bs = 1048576; mv = memoryview(body)
    for off in range(0, len(body), bs):
        part = bytes(mv[off:off + bs]); m = mask[:len(part)]
        out[off:off + len(part)] = strxor(part, m)
    return hdr + bytes(out)


class Cursor:
    def __init__(self, d):
        self.d = d; self.p = 0
    def uint(self):
        v = struct.unpack_from('<I', self.d, self.p)[0]; self.p += 4; return v
    def name(self):
        n = self.uint(); s = self.d[self.p:self.p + n].decode('utf-8'); self.p += n; return s
    def tables(self):
        t = {}
        for _ in range(self.uint()):
            nm = self.name(); t[nm] = self.uint() - PHYS
        return t


def row_locs(data, off):
    U32 = struct.Struct('<I'); ROW = struct.Struct('<qI')
    ln = U32.unpack_from(data, off)[0]; st = off + 4; end = st + ln
    assert data[st:st + 8] == b'LRGB1001'
    cols, recs, *secs = struct.unpack_from('>6I', data, st + 8)
    pos = st + 36 + sum(secs)
    stride, isz = struct.unpack_from('<II', data, pos); pos += 8 + isz
    cnt = recs - 3
    assert pos + cnt * 12 == end
    for _ in range(cnt):
        rid, sid = ROW.unpack_from(data, pos)
        yield rid, sid, pos + 8
        pos += 12


def parse_translations(zip_path):
    z = zipfile.ZipFile(zip_path)
    trans = {}
    for n in z.namelist():
        if n.startswith('text/') and n.endswith('.jsonl'):
            for raw in z.read(n).decode('utf-8', 'replace').splitlines():
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    d = json.loads(raw)
                except Exception:
                    continue
                rid = d.get('id'); txt = d.get('text')
                if rid and txt and str(txt).strip():
                    trans[rid] = txt
    return trans


def build_text(lang_code, zip_path, orig_pool, orig_lang, pool_hdr, lang_hdr, staging):
    pool = orig_pool; lang = orig_lang
    hs = struct.unpack_from('<I', pool, 0)[0]
    total, start, offset_start, string_start, count = struct.unpack_from('<5I', pool, hs)
    base = start - hs; off_table = hs + 20
    U32 = struct.Struct('<I')
    c = Cursor(lang); shared = c.tables(); langs = {}
    for _ in range(c.uint()):
        nm = c.name(); langs[nm] = c.tables()
    rows = []
    for tn, off in langs['jp'].items():
        for rid, sid, keyoff in row_locs(lang, off):
            rows.append((tn, rid, keyoff, sid))
    log(lang_code, 'rows list built', len(rows))
    trans = parse_translations(zip_path)
    log(lang_code, 'translations loaded', len(trans))
    orig_text = {}
    def get_text(sid):
        if sid in orig_text:
            return orig_text[sid]
        oAbs = U32.unpack_from(pool, off_table + sid * 4)[0]
        p = oAbs - base
        ln = struct.unpack_from('<i', pool, p)[0]
        s = '' if ln < 0 else pool[p + 4:p + 4 + ln].decode('utf-8', 'replace')
        orig_text[sid] = s
        return s
    by_payload = {}
    same = 0; miss = 0; hit = 0
    for tn, rid, keyoff, sid in rows:
        txt = trans.get(f'{tn}:{rid}')
        if not txt:
            miss += 1; continue
        hit += 1
        if txt == get_text(sid):
            same += 1; continue
        b = txt.encode('utf-8')
        by_payload.setdefault(b, []).append((keyoff, sid))
    log(lang_code, 'rows', len(rows), 'hit', hit, 'same', same, 'miss', miss,
        'unique payloads', len(by_payload), 'payload bytes', sum(len(b) for b in by_payload))
    new_count = len(by_payload)
    new_string_start = offset_start + 4 * (count + new_count)
    old_string_area = pool[string_start - base:]
    body = bytearray(); body += pool[:hs]
    body += struct.pack('<5I', 0, start, offset_start, new_string_start, count + new_count)
    delta = new_string_start - string_start
    offs = bytearray(4 * (count + new_count))
    for k in range(count):
        struct.pack_into('<I', offs, k * 4, U32.unpack_from(pool, off_table + k * 4)[0] + delta)
    body += offs; body += old_string_area
    slot_of = {}; idx = 0
    for b in sorted(by_payload, key=lambda x: (-len(x), x)):
        newkey = count + idx; idx += 1
        body += struct.pack('<i', len(b)) + b
        slot_of[b] = newkey
    pos = (new_string_start - base) + len(old_string_area)
    for b in sorted(by_payload, key=lambda x: (-len(x), x)):
        struct.pack_into('<I', body, (offset_start - base) + (count + (slot_of[b] - count)) * 4, pos + PHYS)
        pos += 4 + len(b)
    struct.pack_into('<I', body, hs, len(body))
    assert len(body) == new_string_start - base + len(old_string_area) + sum(4 + len(b) for b in by_payload)
    newlang = bytearray(lang); applied = 0
    for b, newkey in slot_of.items():
        for keyoff, sid in by_payload[b]:
            struct.pack_into('<I', newlang, keyoff, newkey); applied += 1
    log(lang_code, 'applied rows', applied)
    log(lang_code, 'building body bytes')
    out_pool = os.path.join(staging, f'phone_pool_{lang_code}.r')
    out_lang = os.path.join(staging, f'phone_lang_{lang_code}.r')
    log(lang_code, 'encrypting pool')
    open(out_pool, 'wb').write(encrypt_mmap(pool_hdr, bytes(body)))
    log(lang_code, 'encrypting lang')
    open(out_lang, 'wb').write(encrypt_mmap(lang_hdr, bytes(newlang)))
    log(lang_code, 'hashing outputs')
    pool_sha = hashlib.sha256(open(out_pool, 'rb').read()).hexdigest()
    lang_sha = hashlib.sha256(open(out_lang, 'rb').read()).hexdigest()
    log(lang_code, 'pool', os.path.getsize(out_pool), pool_sha)
    log(lang_code, 'lang', os.path.getsize(out_lang), lang_sha)
    blob = bytes(body[new_string_start - base + len(old_string_area):])
    suffix = '' if lang_code == 'ru' else '_en'
    ns_name = f'new_strings{suffix}.bin'
    lr_name = f'lang_redirect{suffix}.bin'
    ns_gz_name = ns_name + '.gz'; lr_gz_name = lr_name + '.gz'
    with open(os.path.join(staging, ns_name), 'wb') as f:
        f.write(blob)
    with open(os.path.join(staging, ns_gz_name), 'wb') as rf:
        with gzip.GzipFile(filename='', mode='wb', fileobj=rf, mtime=0, compresslevel=9) as g:
            g.write(blob)
    nl = bytes(newlang)
    runs = []; i = 0; n = len(lang); changed = 0
    while i < n:
        if lang[i] == nl[i]:
            i += 1; continue
        j = i
        while j < n and lang[j] != nl[j]:
            j += 1
        runs.append((i, j - i)); changed += j - i; i = j
    dl = bytearray(b'AZDP1' + struct.pack('<I', len(runs)))
    for off, ln in runs:
        dl += struct.pack('<II', off, ln) + nl[off:off + ln]
    with open(os.path.join(staging, lr_name), 'wb') as f:
        f.write(dl)
    with open(os.path.join(staging, lr_gz_name), 'wb') as rf:
        with gzip.GzipFile(filename='', mode='wb', fileobj=rf, mtime=0, compresslevel=9) as g:
            g.write(bytes(dl))
    info = dict(poolSha=pool_sha, langSha=lang_sha, poolSize=os.path.getsize(out_pool),
                blobAsset=ns_gz_name, deltaAsset=lr_gz_name)
    with open(os.path.join(staging, f'text_info_{lang_code}.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(info))
        f.flush(); os.fsync(f.fileno())
    log(lang_code, 'text phase done')
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(0)


# ---------------- UnityCN / static-text pack builder ----------------

def aes_ecb_enc(k, b):
    return AES.new(k, AES.MODE_ECB).encrypt(b)


def xor16(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def read_cstr(d, o):
    j = d.index(0, o)
    return d[o:j].decode('latin1'), j + 1


class Cipher:
    def __init__(self, info_bytes, info_key):
        dec16 = xor16(aes_ecb_enc(UNITYCN_KEY, info_key), info_bytes)
        self.index = bytearray(16); self.inv_index = bytearray(16)
        for i in range(8):
            self.index[2 * i] = dec16[i] >> 4; self.index[2 * i + 1] = dec16[i] & 0xF
        for i in range(16):
            self.inv_index[self.index[i]] = i
        self.s = bytearray(16)
        for i in range(4):
            b0 = dec16[8 + 2 * i]; b1 = dec16[8 + 2 * i + 1]
            self.s[i] = b0 >> 4; self.s[4 + i] = b0 & 0xF
            self.s[8 + i] = b1 >> 4; self.s[12 + i] = b1 & 0xF

    def r9_at(self, idx):
        return (self.s[12 + ((idx >> 6) & 3)] + self.s[8 + ((idx >> 4) & 3)] +
                self.s[4 + ((idx >> 2) & 3)] + self.s[idx & 3]) & 0xFF

    def encrypt_byte(self, buf, off, idx):
        p = buf[off]; r9 = self.r9_at(idx)
        hi = self.inv_index[((p >> 4) + r9) & 0xF]; lo = self.inv_index[((p & 0xF) + r9) & 0xF]
        buf[off] = (hi << 4) | lo; return p

    def encrypt_block_in_place(self, buf, block_index):
        p = 0; seq_idx = block_index; n = len(buf)
        while p < n:
            b_idx = seq_idx; seq_idx += 1
            tok = self.encrypt_byte(buf, p, b_idx); p += 1; b_idx += 1
            lit_len = tok >> 4
            if lit_len == 15:
                while True:
                    e = self.encrypt_byte(buf, p, b_idx); p += 1; b_idx += 1; lit_len += e
                    if e != 255:
                        break
            p += lit_len
            if p >= n:
                break
            self.encrypt_byte(buf, p, b_idx); p += 1; b_idx += 1
            self.encrypt_byte(buf, p, b_idx); p += 1; b_idx += 1
            if (tok & 0xF) == 15:
                while True:
                    e = self.encrypt_byte(buf, p, b_idx); p += 1; b_idx += 1
                    if e != 255:
                        break


def parse_bundle(d):
    o = 0
    sig, o = read_cstr(d, o)
    ver = struct.unpack_from('>I', d, o)[0]; o += 4
    pv, o = read_cstr(d, o); ev, o = read_cstr(d, o)
    fsize_off = o; fsize = struct.unpack_from('>q', d, o)[0]; o += 8
    cinfo_off = o; c_info, u_info = struct.unpack_from('>II', d, o); o += 8
    flags = struct.unpack_from('>I', d, o)[0]; o += 4
    if ver >= 7:
        o = (o + 15) & ~15
    cipher = None
    if flags & 0x200:
        info_bytes = d[o:o + 16]; info_key = d[o + 16:o + 32]
        cipher = Cipher(info_bytes, info_key)
        o = (o + 65 + 15) & ~15
    blocks_info_off = o
    bi = lz4.block.decompress(d[o:o + c_info], uncompressed_size=u_info)
    bp = 16; bc = struct.unpack_from('>I', bi, bp)[0]; bp += 4
    blocks = []
    for _ in range(bc):
        us, cs, fl = struct.unpack_from('>IIH', bi, bp); bp += 10
        blocks.append([us, cs, fl])
    dc = struct.unpack_from('>I', bi, bp)[0]; bp += 4
    dirs = []
    for _ in range(dc):
        off, sz, fl = struct.unpack_from('>qqI', bi, bp); bp += 20
        j = bi.index(0, bp); nm = bi[bp:j].decode('utf8'); bp = j + 1
        dirs.append([nm, off, sz, fl])
    return dict(d=d, ver=ver, fsize_off=fsize_off, cinfo_off=cinfo_off,
                header_prefix=d[:blocks_info_off], blocks_info_off=blocks_info_off,
                blocks=blocks, dirs=dirs, cipher=cipher, data_hash=bi[:16])


def repack_cn(orig, sf_bytes, block_size=None):
    BLOCK = block_size or orig['blocks'][0][0]
    FLAGS = orig['blocks'][0][2]
    blocks = []; comp = []; pos = 0; idx = 0
    while pos < len(sf_bytes):
        chunk = sf_bytes[pos:pos + BLOCK]
        c = lz4.block.compress(chunk, mode='high_compression', compression=12, store_size=False)
        if FLAGS & 0x100:
            buf = bytearray(c)
            orig['cipher'].encrypt_block_in_place(buf, idx)
            c = bytes(buf)
        blocks.append([len(chunk), len(c), FLAGS]); comp.append(c)
        pos += len(chunk); idx += 1
    new_dirs = [[orig['dirs'][0][0], 0, len(sf_bytes), orig['dirs'][0][3]]]
    bi = bytearray(orig['data_hash']); bi += struct.pack('>I', len(blocks))
    for us, cs, fl in blocks:
        bi += struct.pack('>IIH', us, cs, fl)
    bi += struct.pack('>I', len(new_dirs))
    for nm, off, sz, fl in new_dirs:
        bi += struct.pack('>qqI', off, sz, fl) + nm.encode() + b'\x00'
    bi_comp = lz4.block.compress(bytes(bi), mode='high_compression', compression=12, store_size=False)
    data_start = (orig['blocks_info_off'] + len(bi_comp) + 15) & ~15
    fsize = data_start + sum(len(c) for c in comp)
    out = bytearray(fsize); out[:orig['blocks_info_off']] = orig['header_prefix']
    struct.pack_into('>q', out, orig['fsize_off'], fsize)
    struct.pack_into('>I', out, orig['cinfo_off'], len(bi_comp))
    struct.pack_into('>I', out, orig['cinfo_off'] + 4, len(bi))
    out[orig['blocks_info_off']:orig['blocks_info_off'] + len(bi_comp)] = bi_comp
    wp = data_start
    for c in comp:
        out[wp:wp + len(c)] = c; wp += len(c)
    return bytes(out)


def find_flags_offset(d):
    o = 0
    _, o = read_cstr(d, o); o += 4
    _, o = read_cstr(d, o); _, o = read_cstr(d, o)
    return o + 16


def build_static(lang_code, zip_path, base, staging):
    import warnings
    tmp = tempfile.mkdtemp(prefix='static_')
    try:
        z = zipfile.ZipFile(zip_path)
        src = os.path.join(tmp, 'static-text.r')
        open(src, 'wb').write(z.read('jp/static-text.r'))
        envk = UnityPy.load(src)
        ktt = next(o for o in envk.objects if o.type.name == 'MonoBehaviour').read_typetree()
        log(lang_code, 'static keys', len(ktt.get('list', [])), 'first', ktt.get('list', [])[:1])
        orig_slice_p = os.path.join(base, 'originals', 'statictext_orig.bundle')
        slice_orig = open(orig_slice_p, 'rb').read()
        orig = parse_bundle(slice_orig)
        env = UnityPy.load(orig_slice_p)
        mbo = next(o for o in env.objects if o.type.name == 'MonoBehaviour')
        ott = mbo.read_typetree()
        nmb = dict(ktt)
        nmb['m_GameObject'] = ott.get('m_GameObject', {'m_FileID': 0, 'm_PathID': 0})
        nmb['m_Enabled'] = ott.get('m_Enabled', 1)
        nmb['m_Script'] = ott.get('m_Script', ktt.get('m_Script'))
        nmb['m_Name'] = ott.get('m_Name', 'ast_staticTextKeyConfig')
        mbo.save_typetree(nmb); mbo.assets_file.mark_changed()
        data = bytearray(env.file.save(packer='original'))
        fo = find_flags_offset(data)
        fl = struct.unpack_from('>I', data, fo)[0]
        struct.pack_into('>I', data, fo, fl & ~0x1000)
        fixed = os.path.join(tmp, 'fixed.bundle'); open(fixed, 'wb').write(data)
        env2 = UnityPy.load(fixed)
        sfname = orig['dirs'][0][0]
        obj = env2.file.files.get(sfname) or next(v for v in env2.file.files.values() if hasattr(v, 'save'))
        sf = obj.save()
        built = repack_cn(orig, sf, block_size=262144)
        log(lang_code, 'static CN bundle', len(built), 'slot', ST_SIZE)
        if len(built) > ST_SIZE - 8:
            raise RuntimeError('static-text bundle too big')
        # replace statictext slot in template pack and fix CRCs
        pack = bytearray(open(os.path.join(base, 'y9yul_template.r'), 'rb').read())
        assert len(pack) == PACK_SIZE
        atlas = bytes(pack[ATLAS_OFF:ATLAS_OFF + ATLAS_SIZE])
        assert (__import__('zlib').crc32(atlas) & 0xffffffff) == ATLAS_CRC
        s_slot = bytearray(ST_SIZE); s_slot[:len(built)] = built
        a_slot = bytearray(atlas)
        slots = [a_slot, s_slot]
        pack[ST_OFF:ST_OFF + ST_SIZE] = s_slot
        meta = [(ATLAS_OFF, ATLAS_SIZE, ATLAS_CRC), (ST_OFF, ST_SIZE, ST_CRC)]
        zlib = __import__('zlib')
        base_slot_crc = [zlib.crc32(bytes(s)) & 0xffffffff for s in slots]
        base_pack_crc = zlib.crc32(bytes(pack)) & 0xffffffff
        targets = [ATLAS_CRC, ST_CRC, PACK_CRC]; basec = base_slot_crc + [base_pack_crc]
        tvec = 0
        for i, t in enumerate(targets):
            tvec |= (t ^ basec[i]) << (32 * i)
        slack = [ATLAS_SIZE - len(atlas), ST_SIZE - len(built)]
        idx = max(range(2), key=lambda i: slack[i])
        if slack[idx] < 8:
            raise RuntimeError('not enough padding for CRC fix')
        unknown = []
        for i, (off, size, crc) in enumerate(meta):
            for k in range(32):
                unknown.append((i, size - 4 + (k // 8), k % 8))
        for k in range(32):
            unknown.append((idx, meta[idx][1] - 8 + (k // 8), k % 8))
        cols = []
        for (sidx, pos, bitno) in unknown:
            bi = meta[sidx][0] + pos; bit = 1 << bitno
            pack[bi] ^= bit; slots[sidx][pos] ^= bit; vec = 0
            vec |= ((zlib.crc32(bytes(slots[sidx])) & 0xffffffff) ^ base_slot_crc[sidx]) << (32 * sidx)
            vec |= ((zlib.crc32(bytes(pack)) & 0xffffffff) ^ base_pack_crc) << (32 * 2)
            pack[bi] ^= bit; slots[sidx][pos] ^= bit
            cols.append(vec)
        basis = {}
        for j, v in enumerate(cols):
            comb = 1 << j
            while v:
                p = v.bit_length() - 1
                if p in basis:
                    v ^= basis[p][0]; comb ^= basis[p][1]
                else:
                    basis[p] = (v, comb); break
        v = tvec; comb = 0
        while v:
            p = v.bit_length() - 1
            if p not in basis:
                raise RuntimeError('no CRC solution for static text pack')
            v ^= basis[p][0]; comb ^= basis[p][1]
        for j, (sidx, pos, bitno) in enumerate(unknown):
            if (comb >> j) & 1:
                bi = meta[sidx][0] + pos; bit = 1 << bitno
                pack[bi] ^= bit; slots[sidx][pos] ^= bit
        assert (zlib.crc32(bytes(slots[0])) & 0xffffffff) == ATLAS_CRC
        assert (zlib.crc32(bytes(slots[1])) & 0xffffffff) == ST_CRC
        assert (zlib.crc32(bytes(pack)) & 0xffffffff) == PACK_CRC
        out_pack = os.path.join(staging, f'y9yul_{lang_code}.r')
        open(out_pack, 'wb').write(bytes(pack))
        pack_sha = hashlib.sha256(bytes(pack)).hexdigest()
        asset = 'static_text.bin.gz' if lang_code == 'ru' else 'static_text_en.bin.gz'
        with open(os.path.join(staging, asset), 'wb') as rf:
            with gzip.GzipFile(filename='', mode='wb', fileobj=rf, mtime=0, compresslevel=9) as g:
                g.write(bytes(pack))
        log(lang_code, 'static pack', len(pack), pack_sha, 'asset', asset, os.path.getsize(os.path.join(staging, asset)))
        return dict(jpSha=pack_sha, asset=asset, size=len(pack))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def sha256_file(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def phase_text(args):
    staging = os.path.join(args.out, 'staging')
    os.makedirs(staging, exist_ok=True)
    zip_path = args.ru_zip if args.lang == 'ru' else args.en_zip
    pool_hdr, pool = decrypt_mmap(os.path.join(args.base, 'originals', 'pool_orig.r'))
    lang_hdr, lang = decrypt_mmap(os.path.join(args.base, 'originals', 'lang_orig.r'))
    build_text(args.lang, zip_path, pool, lang, pool_hdr, lang_hdr, staging)


def phase_static(args):
    staging = os.path.join(args.out, 'staging')
    os.makedirs(staging, exist_ok=True)
    zip_path = args.ru_zip if args.lang == 'ru' else args.en_zip
    s = build_static(args.lang, zip_path, args.base, staging)
    with open(os.path.join(staging, 'static_info_%s.json' % args.lang), 'w', encoding='utf-8') as f:
        f.write(json.dumps(s)); f.flush(); os.fsync(f.fileno())
    log(args.lang, 'static phase done')
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(0)


def compose(args):
    base = args.base; out = args.out; staging = os.path.join(out, 'staging')
    info = json.load(open(os.path.join(base, 'base_info.json'), encoding='utf-8'))
    text = {}; static = {}
    for lc in ('ru', 'en'):
        text[lc] = json.load(open(os.path.join(staging, 'text_info_%s.json' % lc), encoding='utf-8'))
        static[lc] = json.load(open(os.path.join(staging, 'static_info_%s.json' % lc), encoding='utf-8'))

    def meta_for(lang_code):
        t = text[lang_code]; s = static[lang_code]
        is_en = lang_code == 'en'
        blob = t['blobAsset']; delta = t['deltaAsset']
        jpAssets = ['font_a00.bin.gz', 'font_b00.bin.gz', 'font_c00.bin.gz',
                    'static_text_en.bin.gz' if is_en else 'static_text.bin.gz']
        asset_names = [blob, delta, 'font_a00.bin.gz', 'font_b00.bin.gz', 'font_c00.bin.gz', jpAssets[3]]
        assets = {n: sha256_file(os.path.join(staging, n)) for n in asset_names}
        orig = {k: info['orig'][k] for k in ('poolSha', 'langSha', 'chsSha', 'poolSize', 'langSize', 'chsSize', 'jpSha', 'jpSize')}
        patch = {
            'poolSha': t['poolSha'], 'langSha': t['langSha'], 'poolSize': t['poolSize'],
            'jpSha': [info['fontPacks']['font_a00']['packSha'], info['fontPacks']['font_b00']['packSha'],
                      info['fontPacks']['font_c00']['packSha'], s['jpSha']]
        }
        return {
            'schema': 1, 'minAppVersionCode': 6, 'language': lang_code,
            'releaseTag': args.tag, 'kibotlVersion': os.environ.get('KIBOTL_TAG', ''),
            'resourceVersion': info['resourceVersion'], 'clientVersion': info['clientVersion'],
            'gamePackage': 'com.Yostar.AzurpromiliaJP',
            'blobAsset': blob, 'deltaAsset': delta,
            'jpNames': info['orig']['jpNames'], 'jpLabels': info['orig']['jpLabels'], 'jpAssets': jpAssets,
            'orig': orig, 'patch': patch, 'assets': assets
        }

    ru = meta_for('ru'); en = meta_for('en')
    ru['prev'] = {'poolSha': en['patch']['poolSha'], 'langSha': en['patch']['langSha'], 'jpSha': en['patch']['jpSha']}
    en['prev'] = {'poolSha': ru['patch']['poolSha'], 'langSha': ru['patch']['langSha'], 'jpSha': ru['patch']['jpSha']}
    for lang_code, m, zipname in (('ru', ru, 'android_patch.zip'), ('en', en, 'android_patch_en.zip')):
        mp = os.path.join(out, 'patch.json' if lang_code == 'ru' else 'patch_en.json')
        open(mp, 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=1))
        zp = os.path.join(out, zipname)
        with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zz:
            zz.write(mp, 'patch.json')
            for n in m['assets'].keys():
                zz.write(os.path.join(staging, n), n)
        log(zipname, os.path.getsize(zp), sha256_file(zp))
    result = {
        'tag': args.tag, 'kibotlTag': os.environ.get('KIBOTL_TAG', ''),
        'ru': {'poolSha': ru['patch']['poolSha'], 'langSha': ru['patch']['langSha'],
               'zipSha': sha256_file(os.path.join(out, 'android_patch.zip')),
               'zipSize': os.path.getsize(os.path.join(out, 'android_patch.zip'))},
        'en': {'poolSha': en['patch']['poolSha'], 'langSha': en['patch']['langSha'],
               'zipSha': sha256_file(os.path.join(out, 'android_patch_en.zip')),
               'zipSize': os.path.getsize(os.path.join(out, 'android_patch_en.zip'))},
    }
    open(os.path.join(out, 'build_info.json'), 'w', encoding='utf-8').write(json.dumps(result, indent=1))
    log('BUILD OK', json.dumps(result))
    sys.stdout.flush(); sys.stderr.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', required=True)
    ap.add_argument('--ru-zip', required=True)
    ap.add_argument('--en-zip', required=True)
    ap.add_argument('--tag', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--phase', default='')
    ap.add_argument('--lang', default='')
    args = ap.parse_args()
    if args.phase == 'text':
        phase_text(args); return
    if args.phase == 'static':
        phase_static(args); return
    os.makedirs(args.out, exist_ok=True)
    staging = os.path.join(args.out, 'staging'); os.makedirs(staging, exist_ok=True)
    info = json.load(open(os.path.join(args.base, 'base_info.json'), encoding='utf-8'))
    for zpath in (args.ru_zip, args.en_zip):
        z = zipfile.ZipFile(zpath)
        for n, meta in info['kibotlFonts'].items():
            b = z.read(n)
            if hashlib.sha256(b).hexdigest() != meta['sha256']:
                raise RuntimeError('KiboTL font %s changed — manual Android font rebuild is required' % n)
    log('fonts unchanged in KiboTL release ✓')
    for name in ('font_a00.bin.gz', 'font_b00.bin.gz', 'font_c00.bin.gz'):
        shutil.copy2(os.path.join(args.base, 'fonts', name), os.path.join(staging, name))
    import subprocess
    for phase in ('text', 'static'):
        for lc in ('ru', 'en'):
            cmd = [sys.executable, os.path.abspath(__file__), '--base', args.base, '--ru-zip', args.ru_zip,
                   '--en-zip', args.en_zip, '--tag', args.tag, '--out', args.out, '--phase', phase, '--lang', lc]
            log('running', phase, lc)
            rc = subprocess.run(cmd).returncode
            if rc != 0:
                raise RuntimeError('%s build for %s failed with code %d' % (phase, lc, rc))
    compose(args)


if __name__ == '__main__':
    main()
