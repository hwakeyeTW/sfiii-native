"""Invented bytes only; independently construct source and reference manifests.

No external release, real translation, game operands or image is used. The
private fixture pins are deliberately not an argument of the public API.
"""
from dataclasses import FrozenInstanceError, replace
import hashlib
import io
import json
from pathlib import Path
import stat
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
if (ROOT / '.local/saturn-recomp/src').is_dir():
    sys.path.insert(0, str(ROOT / '.local/saturn-recomp/src'))
from localization import resource_plan as rp
from saturnrecomp.disc import Disc, manifest
from disc_profile import content_id, data_track_id, program_candidates_id


def sha(b):
    return hashlib.sha256(b).hexdigest()


def ids(m):
    return content_id(m), data_track_id(m), program_candidates_id(m)


def zipped(rows):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, value in rows:
            z.writestr(name, value)
    return out.getvalue()


def both(n, width):
    return n.to_bytes(width, 'little') + n.to_bytes(width, 'big')


def rec(lba, size, name, directory=False):
    n = len(name)
    b = bytearray(33+n+(n % 2 == 0))
    b[0] = len(b)
    b[2:10], b[10:18] = both(lba, 4), both(size, 4)
    b[25], b[28:32], b[32], b[33:33+n] = 2 if directory else 0, both(1, 2), n, name
    return b


def msf(n):
    return f'{n//4500:02d}:{n//75%60:02d}:{n%75:02d}'


# This small fixture writer exists only in the test. Raw sectors deliberately
# have invented padding (P1 does not claim EDC/ECC or runtime parity).
PCM = b'invented-pcm'.ljust(2352, b'p')
PREGAP = b'invented-pregap'.ljust(2352, b'g')


def disc_fixture(path, files, combined=False):
    path.mkdir(parents=True, exist_ok=True)
    block, root_size, root_lba = 2048, 6144, 20
    at = root_lba + root_size//block
    root = bytearray(root_size)
    pos = 0
    image = bytearray(at*block)
    def entry(b):
        nonlocal pos
        if pos % block + len(b) > block:
            pos = (pos//block+1)*block
        root[pos:pos+len(b)] = b
        pos += len(b)
    entry(rec(root_lba, root_size, b'\0', True))
    entry(rec(root_lba, root_size, b'\1', True))
    for name in sorted(files, key=lambda x: (x != '/1ST.BIN', x)):
        payload = files[name]
        entry(rec(at, len(payload), (name[1:]+';1').encode('ascii')))
        padded = payload.ljust((len(payload)+block-1)//block*block, b'\0')
        image.extend(padded)
        at += len(padded)//block
    entry(rec(at+1, len(PCM), b'AUDIO.DA;1'))
    assert pos <= root_size
    image[root_lba*block:root_lba*block+root_size] = root
    image[:16] = b'SEGA SEGASATURN '
    image[0x20:0x2a] = b'FAKE-00001'
    image[0x2a:0x30] = b'V1.000'
    image[0x40:0x50] = b'J'.ljust(16)
    image[0xe0:0xf8] = struct.pack('>6I', 256, 0, 0, 0, 0x06004000, 0)
    pvd = bytearray(block)
    pvd[:7] = b'\x01CD001\x01'
    pvd[80:88], pvd[128:132] = both(at, 4), both(block, 2)
    pvd[156:190] = rec(root_lba, root_size, b'\0', True)
    image[16*block:17*block] = pvd
    image[17*block:17*block+7] = b'\xffCD001\x01'
    raw = b''.join((b'\0'+b'\xff'*10+b'\0'+b'\0'*3+b'\1'+image[i:i+block]+b'\0'*288)
                   for i in range(0, len(image), block))
    data = path/'data.bin'
    data.write_bytes(raw+(PREGAP+PCM if combined else b''))
    cue = 'FILE "data.bin" BINARY\n TRACK 01 MODE1/2352\n INDEX 01 00:00:00\n'
    if not combined:
        (path/'audio.bin').write_bytes(PREGAP+PCM)
        cue += 'FILE "audio.bin" BINARY\n'
    cue += f' TRACK 02 AUDIO\n INDEX 00 {msf(at if combined else 0)}\n INDEX 01 {msf(at+1 if combined else 1)}\n'
    c = path/'disc.cue'
    c.write_bytes(cue.encode('ascii'))
    return c, (at, 1, 1), (sha(raw), sha(PREGAP), sha(PCM))


def read_manifest(cue):
    d = Disc(str(cue))
    try:
        return manifest(d)
    finally:
        for f in d._fh.values():
            f.close()


def fixture():
    before, after, members, ops = {}, {}, {}, []
    def subst(path, group, old, new, option=None, prefix=b'|', times=1, alt=None):
        # Separate oracle bytes are constructed here, not by the plan's matcher.
        oldbytes = (prefix+old)*times
        finalbytes = (prefix+(new if option is None else old))*times
        before[path] = before.get(path, b'')+oldbytes
        after[path] = after.get(path, b'')+finalbytes
        op = dict(op=group, file=path, olds=[old.hex()] + ([alt.hex()] if alt else []), new=new.hex())
        if group == 'subst':
            op['soft'] = True
        if option:
            op['option'] = option
        ops.append(op)
    def payload(path, old, new, splash=False, sha_required=False):
        before[path], after[path] = old, new
        member = 'common/NOWLOAD.SPR' if path == '/NOWLOAD.SPR' else 'sc1'+path
        members[member] = new
        op = dict(op='replace', file=path, data=member)
        if splash:
            op['skip_if_same'] = True
        if sha_required:
            op['sha1'] = hashlib.sha1(new).hexdigest()
        ops.append(op)
    for i in range(3):
        old = f'invented-name-old-{i}'.encode().ljust(104, b'a')
        new = f'invented-name-new-{i}'.encode().ljust(104, b'b')
        # Alias only at identical old/new byte identity; never a second site.
        subst('/X032.BIN', 'port', old, new, alt=new if i == 2 else bytes([65+i])*104)
    before['/1ST.BIN'] = after['/1ST.BIN'] = b'first-read-invented-JP-marker'
    ops.append(dict(op='port', file='/1ST.BIN', olds=[b'invented-CN-marker'.hex()], new=b'invented-JP-marker'.hex()))
    payload('/NOWLOAD.SPR', b'invented-loading', b'invented-loading', True)
    for i, path in enumerate(['/X5ASPI_1.BIN']+[f'/X5TEST_{n:02d}.BIN' for n in range(81)]):
        payload(path, f'original-{i}'.encode(), f'replacement-{i}'.encode()*(i%3+1), sha_required=True)
    payload('/LOGO.SPR', b'invented-logo', b'invented-logo', True)
    payload('/STTL1.SPR', b'invented-title', b'invented-localized-title')
    for path in ('/X031.BIN', '/X033.BIN', '/X046.BIN'):
        subst(path, 'subst', b'old-hagane', b'new-hagane')
    for path in ('/X031.BIN', '/X033.BIN'):
        subst(path, 'subst', b'grow-old-A', b'grow-new-A', 'max_growth', times=2, alt=b'grow-old-B')
    for n, option in enumerate(('exp_x2', 'gold_x2', 'friend_x2', 'friend_x2', 'friend_nodrop')):
        subst('/X013.BIN', 'subst', f'opt-old-{n}'.encode(), f'opt-new-{n}'.encode(), option)
    before['/KEEP.BIN'] = after['/KEEP.BIN'] = b'invented-keep'
    discs = {'sc1': dict(title='invented', detect='/X5ASPI_1.BIN', ops=ops)}
    for s in ('sc2', 'sc3', 'pd'):
        name = s+'/inert.bin'
        members[name] = b'inert-not-a-game-file'
        discs[s] = dict(title='inert', detect='/INERT.BIN', ops=[dict(op='replace', file='/INERT.BIN', data=name)])
    man = dict(name='invented', version='1.3.0', discs=discs, prefix_table=[None]*224)
    return before, after, man, members


class ResourcePlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.before, self.after, self.man, self.members = fixture()
        self.cue, frames, tracks = disc_fixture(self.root/'original', self.before)
        oracle, _, _ = disc_fixture(self.root/'oracle', self.after, combined=True)
        self.pins = rp._Pins((), ids(read_manifest(self.cue)), ids(read_manifest(oracle)),
                             ('FAKE-00001', 'V1.000'), frames, tracks)
        self.archive = self.root/'resources.zip'
        self.pack()

    def pack(self, *, raw_manifest=None, inner_rows=None, outer_rows=None):
        raw = raw_manifest if raw_manifest is not None else json.dumps(self.man).encode('utf-8')
        inner = zipped([('manifest.json', raw)]+(list(self.members.items()) if inner_rows is None else inner_rows))
        outer = zipped([('release/patchdata.zip', inner)]+(outer_rows or [('release/README.txt', b'invented-release')]))
        self.archive.write_bytes(outer)
        self.pins = replace(self.pins, asset=tuple((len(x), sha(x)) for x in (outer, inner, raw)))

    def admit(self, config=None, cue=None, legal=True, origin='external_local'):
        return rp._admit(cue or self.cue, self.archive, config, legal, origin, self.pins)

    def deny(self, code=None, **kw):
        with self.assertRaises(rp.AdmissionError) as cm:
            self.admit(**kw)
        if code:
            self.assertEqual(cm.exception.code, code)

    def repin_source(self):
        cue, frames, hashes = disc_fixture(self.cue.parent, self.before)
        self.pins = replace(self.pins, frames=frames, track_hashes=hashes, source_ids=ids(read_manifest(cue)))

    @property
    def ops(self):
        return self.man['discs']['sc1']['ops']

    def test_complete_ordered_plan(self):
        p = self.admit()
        self.assertEqual((len(p.operations), len(p.files), len(p.rights)), (99, 91, 85))
        self.assertEqual([o.index for o in p.operations], list(range(99)))
        self.assertEqual(sum(o.enabled for o in p.operations), 92)
        self.assertEqual(sum(f.payload is not None for f in p.files), 87)
        self.assertEqual({o.group for o in p.operations}, dict(rp.GROUPS).keys())
        for f in p.files:
            self.assertEqual(f.before, rp.Identity.of(self.before[f.target]))
            self.assertEqual(f.after, rp.Identity.of(self.after[f.target]))
            self.assertEqual(f.payload, self.after[f.target] if self.after[f.target] != self.before[f.target] else None)
            if f.target.startswith('/X5'):
                self.assertEqual(f.structure_status, 'X5_STRUCTURE_UNVERIFIED')
        self.assertEqual(p.target_ids, self.pins.target_ids)
        self.assertEqual(sum(x.classification == 'EXCLUDED' for x in p.rights), 2)
        self.assertEqual(sum(x.classification == 'UNKNOWN' for x in p.rights), 83)
        self.assertTrue(all(not x.allowed_distribution for x in p.rights))
        self.assertEqual(sum(o.enabled and o.action == 'verify' for o in p.operations), 3)
        self.assertEqual(sum(not o.enabled and o.action == 'verify' for o in p.operations), 7)
        self.assertEqual(p.schema, 'sf3-tc-resource/1')
        self.assertEqual((p.mapping_status, p.runtime_status), ('NOT_CHECKED', 'NOT_CHECKED'))
        self.assertNotIn(str(self.root).encode(), p.canonical_bytes())
        self.assertEqual(p.resource_plan_id, sha(b'SF3-RESOURCE-PLAN-1\n'+p.canonical_bytes()))

    def test_frozen_plan_and_owned_payload(self):
        p = self.admit()
        with self.assertRaises(FrozenInstanceError):
            p.files = ()
        with self.assertRaises(FrozenInstanceError):
            p.files[0].target = '/OTHER.BIN'
        self.assertIsInstance(p.files[0].payload, bytes)
        self.assertIsInstance(p.operations[0].spans, tuple)
        saved = p.files[0].payload
        self.archive.unlink()
        self.assertEqual(p.files[0].payload, saved)

    def test_split_combined_unicode_and_deterministic_identity(self):
        a = self.admit()
        cue, _, _ = disc_fixture(self.root/'\u6e2c\u8a66', self.before, combined=True)
        b = self.admit(cue=cue, config=dict(reversed(rp.DEFAULTS)))
        self.assertEqual(a.resource_plan_id, b.resource_plan_id)
        self.assertEqual(a.canonical_bytes(), b.canonical_bytes())
        self.assertNotEqual(a.source, b.source)
        self.assertEqual(a.source.tracks, b.source.tracks)

    def test_production_pin_cannot_admit_invented_asset(self):
        with self.assertRaises(rp.AdmissionError):
            rp.admit_resource_plan(self.cue, self.archive, legal_use_confirmed=True)
        with self.assertRaises(TypeError):
            rp.admit_resource_plan(self.cue, self.archive, legal_use_confirmed=True, pins=self.pins)

    def test_configuration_and_rights_rejections(self):
        for c in ({'language': 'ja'}, {'fix_hagane_mp': False}, {'other': False},
                  {'fix_hagane_mp': 1}, {'max_growth': 0}, {'exp_x2': 'false'}, *({x: True} for x in rp.OPTIONS)):
            with self.subTest(config=c):
                self.deny('CONFIG_UNSUPPORTED', config=c)
        self.deny('RIGHTS_PENDING', legal=False)
        self.deny('RIGHTS_PENDING', legal=1)
        self.deny('RIGHTS_PENDING', origin='bundled')

    def test_member_rights_are_exact_and_separate(self):
        ident = rp.Identity.of(b'invented-resource')
        for classification in ('MIT', 'MIXED', 'EXCLUDED', 'UNKNOWN'):
            proof = rp._MemberProof('x', ident.sha256, classification, 'invented-proof-only')
            local = rp._rights('x', ident, proof=proof)
            self.assertEqual(local.allowed_distribution, classification == 'MIT')
            if classification == 'MIT':
                self.assertTrue(rp._rights('x', ident, proof=proof, bundled=True).allowed_distribution)
            else:
                with self.assertRaises(rp.AdmissionError):
                    rp._rights('x', ident, proof=proof, bundled=True)
            with self.assertRaises(rp.AdmissionError):
                rp._rights('x', rp.Identity.of(b'different'), proof=proof)
        with self.assertRaises(rp.AdmissionError):
            rp._rights('x', ident, bundled=True)

    def test_outer_identity(self):
        self.archive.write_bytes(self.archive.read_bytes()+b'x')
        self.deny('INPUT_LIMIT')

    def test_nested_and_manifest_pins(self):
        p = self.pins
        for index, code in ((1, 'NESTED_MISMATCH'), (2, 'MANIFEST_MISMATCH')):
            with self.subTest(code=code):
                pins = list(p.asset)
                pins[index] = (pins[index][0], '0'*64)
                self.pins = replace(p, asset=tuple(pins))
                self.deny(code)

    def test_ambiguous_nested(self):
        self.pack(outer_rows=[('other/patchdata.zip', b'extra')])
        self.deny('ARCHIVE_NESTED')

    def test_duplicate_case_and_unsafe_paths(self):
        entries = list(self.members.items())
        for name in ('sc1/X5ASPI_1.BIN', 'sc1/x5aspi_1.bin', 'SC1/other.bin', '../extra', '/extra',
                     'C:/extra', 'sc1\\extra', 'CON.txt', 'sc1/NUL', 'x/../y', 'A\u0301.txt'):
            with self.subTest(name=name), warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)
                self.pack(inner_rows=entries+[(name, b'invented')])
                self.deny()

    def test_extra_missing_and_nonregular_entries(self):
        rows = list(self.members.items())
        self.pack(inner_rows=rows+[('extra.bin', b'extra')])
        self.deny('ZIP_MEMBER_SET')
        self.pack(inner_rows=rows[1:])
        self.deny('ZIP_MEMBER_SET')
        link = zipfile.ZipInfo('link')
        link.create_system, link.external_attr = 3, (stat.S_IFLNK | 0o777)<<16
        self.pack(inner_rows=rows+[(link, b'target')])
        self.deny('ZIP_ENTRY')

    def test_crc_and_hidden_local_record(self):
        raw = bytearray(self.archive.read_bytes())
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            i = z.getinfo('release/README.txt')
            off = i.header_offset
            n, x = struct.unpack_from('<HH', raw, off+26)
            raw[off+30+n+x] ^= 0x80
        self.archive.write_bytes(raw)
        self.pins = replace(self.pins, asset=((len(raw), sha(raw)),)+self.pins.asset[1:])
        self.deny()
        self.pack()
        raw = b'PK\x03\x04invented-hidden'+self.archive.read_bytes()
        self.archive.write_bytes(raw)
        self.pins = replace(self.pins, asset=((len(raw), sha(raw)),)+self.pins.asset[1:])
        self.deny('ZIP_HIDDEN')

    def test_duplicate_json_and_schema(self):
        self.pack(raw_manifest=b'{"version":"1.3.0","version":"1.3.0"}')
        self.deny('JSON_DUPLICATE')
        self.man['version'] = '1.3.1'
        self.pack()
        self.deny('MANIFEST_SCHEMA')

    def test_incomplete_or_misordered_plan(self):
        self.ops.pop()
        self.pack()
        self.deny('PLAN_COUNT')
        self.before, self.after, self.man, self.members = fixture()
        self.ops[0], self.ops[3] = self.ops[3], self.ops[0]
        self.pack()
        self.deny('PLAN_COUNT')

    def test_unknown_operation_and_option(self):
        self.ops[0]['op'] = 'execute'
        self.pack()
        self.deny('PLAN_OPERATION')
        self.before, self.after, self.man, self.members = fixture()
        self.ops[-1]['option'] = 'unknown'
        self.pack()
        self.deny('PLAN_OPTION')

    def test_member_sha1_and_flags(self):
        self.ops[5]['sha1'] = '0'*40
        self.pack()
        self.deny('MEMBER_SHA1')
        self.before, self.after, self.man, self.members = fixture()
        self.ops[-1]['soft'] = False
        self.pack()
        self.deny('PLAN_FLAGS')

    def test_source_digest_and_cue_layout(self):
        track = self.cue.parent/'data.bin'
        raw = track.read_bytes()
        track.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        self.deny('SOURCE_MISMATCH')
        track.write_bytes(raw)
        self.cue.write_bytes(self.cue.read_bytes().replace(b'00:00:01', b'00:00:02'))
        self.deny('SOURCE_LAYOUT')

    def test_source_unsafe_and_missing(self):
        raw = self.cue.read_bytes()
        self.cue.write_bytes(raw.replace(b'data.bin', b'../data.bin'))
        self.deny('SOURCE_PATH')
        self.cue.write_bytes(raw)
        (self.cue.parent/'audio.bin').unlink()
        self.deny()

    def test_wrong_logical_identity_even_with_raw_pin(self):
        self.pins = replace(self.pins, source_ids=('0'*64,)+self.pins.source_ids[1:])
        self.deny('SOURCE_MISMATCH')

    def test_already_mixed_and_soft_miss(self):
        self.before['/X031.BIN'] = self.before['/X031.BIN'].replace(b'old-hagane', b'new-hagane')
        self.repin_source()
        self.deny('PLAN_MATCH_COUNT')
        self.before['/X031.BIN'] = self.before['/X031.BIN'].replace(b'new-hagane', b'bad-hagane')
        self.repin_source()
        self.deny('PLAN_MATCH_COUNT')

    def test_name_alias_second_site_and_overlapping_ops(self):
        self.before['/X032.BIN'] += bytes.fromhex(self.ops[2]['new'])
        self.repin_source()
        self.deny('PLAN_MATCH_COUNT')
        self.before, self.after, self.man, self.members = fixture()
        self.repin_source()
        self.ops[1]['olds'], self.ops[1]['new'] = self.ops[0]['olds'], self.ops[0]['new']
        self.pack()
        self.deny('PLAN_OVERLAP')

    def test_splash_noop_off_anchor_and_output_identity(self):
        self.before['/NOWLOAD.SPR'] = b'changed-loading'
        self.repin_source()
        self.deny('SPLASH_MISMATCH')
        self.before, self.after, self.man, self.members = fixture()
        self.before['/X013.BIN'] = self.before['/X013.BIN'].replace(b'opt-old-0', b'opt-new-0')
        self.repin_source()
        self.deny('OPTION_ANCHOR')
        self.before, self.after, self.man, self.members = fixture()
        self.repin_source()
        self.pins = replace(self.pins, target_ids=('0'*64,)+self.pins.target_ids[1:])
        self.deny('OUTPUT_MISMATCH')

    def test_archive_and_json_limits(self):
        for name, value in (('MAX_ENTRIES', 2), ('MAX_MEMBER', 8), ('MAX_TOTAL', 32)):
            with self.subTest(limit=name), patch.object(rp, name, value):
                self.deny('ZIP_LIMIT')
        self.pack(raw_manifest=b'['*30+b'0'+b']'*30)
        self.deny('JSON_LIMIT')

    def test_reader_pin_and_archive_input_drift(self):
        original = rp._plan_files
        def mutate(*args):
            plan = original(*args)
            data = self.archive.read_bytes()
            self.archive.write_bytes(data[:-1]+bytes([data[-1]^1]))
            return plan
        with patch.object(rp, '_plan_files', side_effect=mutate):
            self.deny('INPUT_DRIFT')
        self.pack()
        # Exercise the real source guard against an invented different module.
        import disc_profile
        other = self.root/'other.py'
        other.write_text('# not the pinned reader')
        with patch.object(disc_profile, '__file__', str(other)):
            self.deny('READER_MISMATCH')

    def test_same_offset_same_bytes_alias(self):
        old = bytes.fromhex(self.ops[2]['olds'][0])
        new = bytes.fromhex(self.ops[2]['new'])
        self.before['/X032.BIN'] = self.before['/X032.BIN'].replace(old, new)
        self.repin_source()
        p = self.admit()
        span, = p.operations[2].spans
        self.assertEqual(span.before_sha256, span.after_sha256)
        self.assertEqual(next(f for f in p.files if f.target == '/X032.BIN').payload, self.after['/X032.BIN'])

    def test_wrong_pattern_and_unexpected_fields(self):
        self.ops[0]['new'] = '01'
        self.pack()
        self.deny('PLAN_PATTERN')
        self.before, self.after, self.man, self.members = fixture()
        self.ops[0]['execute'] = 'invented'
        self.pack()
        self.deny('PLAN_FIELDS')

    def test_unreferenced_empty_directory_and_file_parent(self):
        rows = list(self.members.items())
        self.pack(inner_rows=rows+[('empty/', b'')])
        self.deny('ZIP_MEMBER_SET')
        self.pack(inner_rows=rows+[('sc1', b'file-not-directory')])
        self.deny('ZIP_COLLISION')

    def test_inputs_unchanged(self):
        paths = [self.archive, self.cue, self.cue.parent/'data.bin', self.cue.parent/'audio.bin']
        before = [sha(p.read_bytes()) for p in paths]
        self.admit()
        self.deny('CONFIG_UNSUPPORTED', config={'language': 'ja'})
        self.assertEqual(before, [sha(p.read_bytes()) for p in paths])


if __name__ == '__main__':
    unittest.main()
