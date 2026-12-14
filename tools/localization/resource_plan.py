"""Dormant SC1 resource admission; no disc writer, placement or Play entry point.

SC1 semantics: TC-Patch v1.3.0 make_patch.py/patcher.py (tag below), and
SF3-002B / SF3-004A-P1. Independent strict implementation: the upstream
first-match, already-patched and soft-skip paths cannot serve as admission.
Reuse saturn-recomp's Disc/manifest and existing disc_profile identities.
Only the fixed external local release is admitted. Legal-use confirmation is
an attestation, not proof of redistribution rights. No bundled payloads.
Private _Pins/_admit are for invented tests, not a production override API.
"""
from collections import Counter
from dataclasses import asdict, dataclass, field
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import struct
import unicodedata
import zipfile

from disc_profile import content_id, data_track_id, program_candidates_id

SCHEMA = 'sf3-tc-resource/1'
TRANSFORM = 'sc1-strict-1'
TAG = '1b5600e201b71b8137b6275c63a46d3d86f197e5'
RIGHTS_REV = '9d79db0d48bfc0c460b79b755c4e638d68641175'
READER_REV = 'c8b724dc8140431a21627fc4c8c98b75a5346ca7'
NOTICE = 'TC-Patch MIT Copyright (c) 2026 Chienlin; see LICENSE/README at rights_commit; SEGA and third-party translation exclusions apply'
OPTIONS = ('max_growth', 'exp_x2', 'gold_x2', 'friend_x2', 'friend_nodrop')
DEFAULTS = (('language', 'zh-Hant'), ('fix_hagane_mp', True)) + tuple((k, False) for k in OPTIONS)
GROUPS = (('NAME_TABLE', 3), ('JP_SPLASH', 3), ('X5_TEXT_FONT', 82), ('CHAPTER_TITLE', 1),
          ('HAGANE_MP', 3), ('MAX_GROWTH', 2), ('EXP_X2', 1), ('GOLD_X2', 1),
          ('FRIEND_X2', 2), ('FRIEND_NODROP', 1))
MAX_MEMBER = 64 * 1024**2
MAX_TOTAL = 256 * 1024**2
MAX_ENTRIES = 8192
MAX_JSON = 8 * 1024**2
MAX_CUE = 65536
SECTOR = 2352


class AdmissionError(ValueError):
    """Stable reason code only; no host paths, operands or resource contents."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _require(condition, code):
    if not condition:
        raise AdmissionError(code)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii')


@dataclass(frozen=True, slots=True)
class Identity:
    size: int
    sha1: str
    sha256: str

    @classmethod
    def of(cls, data):
        return cls(len(data), hashlib.sha1(data).hexdigest(), _sha(data))


@dataclass(frozen=True, slots=True)
class SourceWitness:
    cue: Identity
    files: tuple[Identity, ...]   # CUE FILE order; not host paths
    tracks: tuple[Identity, ...]  # data, stored pregap, PCM, independent of FILE splitting


@dataclass(frozen=True, slots=True)
class MemberRight:
    member: str
    identity: Identity
    source_commit: str
    rights_commit: str
    classification: str
    origin: str
    notice: str
    allowed_distribution: bool
    evidence: str | None


@dataclass(frozen=True, slots=True)
class Span:
    offset: int
    length: int
    before_sha256: str
    after_sha256: str


@dataclass(frozen=True, slots=True)
class Operation:
    index: int
    kind: str
    group: str
    target: str
    option: str | None
    enabled: bool
    action: str
    member: str | None
    spans: tuple[Span, ...]


@dataclass(frozen=True, slots=True)
class FilePlan:
    target: str
    before: Identity
    after: Identity
    operations: tuple[int, ...]
    structure_status: str
    payload: bytes | None  # complete changed logical file; None means verified unchanged
    byte_status: str = field(init=False, default='VERIFIED')


@dataclass(frozen=True, slots=True)
class ValidatedResourcePlan:
    """Only successful admission returns this value; all nested values immutable.

    Payload ownership: bytes are final logical-file snapshots, not paths or
    patch instructions to execute again. P2 must verify their after identity,
    rebind SourceWitness to actual input and allocate geometry exactly once.
    No mapping, capacity, runtime, permission-to-distribute or Play verdict.
    """
    source_ids: tuple[str, str, str]
    target_ids: tuple[str, str, str]
    source: SourceWitness
    asset: tuple[Identity, Identity, Identity]  # outer, inner, manifest
    config: tuple[tuple[str, str | bool], ...]
    rights: tuple[MemberRight, ...]
    operations: tuple[Operation, ...]
    files: tuple[FilePlan, ...]
    schema: str = field(init=False, default=SCHEMA)
    transform: str = field(init=False, default=TRANSFORM)
    mapping_status: str = field(init=False, default='NOT_CHECKED')
    runtime_status: str = field(init=False, default='NOT_CHECKED')

    def canonical_bytes(self):
        # Raw track identity is bound; host paths and CUE/FILE packaging witness
        # are separate. Geometry/view/build IDs are NOT this domain.
        return _canonical(dict(schema=self.schema, transform=self.transform, scenario=1,
            source_commit=TAG, rights_commit=RIGHTS_REV, reader_commit=READER_REV,
            legal_use_attested=True, asset_origin='external_local', asset_distribution=False,
            source_ids=self.source_ids, target_ids=self.target_ids,
            tracks=[asdict(x) for x in self.source.tracks], asset=[asdict(x) for x in self.asset],
            config=self.config, rights=[asdict(x) for x in self.rights],
            operations=[asdict(x) for x in self.operations],
            files=[dict(target=f.target, before=asdict(f.before), after=asdict(f.after),
                        operations=f.operations, byte_status=f.byte_status, structure_status=f.structure_status) for f in self.files]))

    @property
    def resource_plan_id(self):
        return _sha(b'SF3-RESOURCE-PLAN-1\n' + self.canonical_bytes())


@dataclass(frozen=True, slots=True)
class _Pins:
    asset: tuple[tuple[int, str], ...]
    source_ids: tuple[str, str, str]
    target_ids: tuple[str, str, str]
    header: tuple[str, str]
    frames: tuple[int, int, int]
    track_hashes: tuple[str, str, str]


_V130 = _Pins(
    ((12155996, '978867858ad5e9ec702801efc73012a6839bc9e51d4e39d45c664b1915ed4941'),
     (10843288, 'dcde05cd6d9b58c0223c9a10b20ccf99a8872e4e8f4ad097f3e6ab283d4a25f7'),
     (68970, 'e35c2d1382cc1d95ed321fa338770b393f9e00d7ed6f7d1ec72caa8bb307f0bb')),
    ('8d665805d0a2dfbef2ebc1d617435d46916b4c35caed2151d761c2db5d921e4d',
     '0ac96e1124010e22689e1866842f41da248e78c1153da56aa686c2d3abc10f36',
     '5d7a1ff3db78497dd4b7f8ef430f9639bb5df6400ba724804253be472ef3fd8a'),
    ('b154522015bdded8cca59b5bddc37f1f128dcb80f7d2e605d0a86f989f574dad',
     'ecf85eb31d573e5f687209e8ab54eac5c10c55e70d6859bce7b8cd9052fa76a0',
     'e76aea4f1d734158a35920623415030a7750f375134a69c9d260eef7540893c2'),
    ('GS-9175', 'V1.006'), (105437, 150, 623),
    ('6eae091e9a8b9418dda8f5984b44baafc20c093aff2826e9d1dff5c8cb92d732',
     '19f0212a2c85ff556ebeb0e7ec8d5ac64299145a606f207ac650c4aab24bf73c',
     '0a9bcfb29ca85018d85c514f5f29b0448d15e7cafedf8347cb7186af341674ee'))


def _config(requested):
    values = dict(DEFAULTS)
    _require(requested is None or type(requested) is dict, 'CONFIG_UNSUPPORTED')
    for key, value in (requested or {}).items():
        _require(key in values and type(value) is type(values[key]) and value == values[key],
                 'CONFIG_UNSUPPORTED')
    return DEFAULTS


def _safe_part(name):
    devices = {'CON', 'PRN', 'AUX', 'NUL'} | {f'{p}{i}' for p in ('COM', 'LPT') for i in range(1, 10)}
    return (isinstance(name, str) and 0 < len(name) <= 240 and name not in ('.', '..')
            and name == unicodedata.normalize('NFC', name) and name[-1] not in '. '
            and not any(ord(c) < 32 or ord(c) == 127 or c in '<>:"/\\|?*' for c in name)
            and name.split('.')[0].upper() not in devices)


def _regular(path):
    _require(not path.is_symlink() and stat.S_ISREG(path.stat().st_mode), 'INPUT_NOT_REGULAR')
    return path.stat().st_size


def _read_input(path, limit):
    size = _regular(path)
    _require(size <= limit, 'INPUT_LIMIT')
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    _require(len(data) == size and len(data) <= limit, 'INPUT_DRIFT')
    return data


def _pinned(data, pin, code):
    _require((len(data), _sha(data)) == pin, code)
    return Identity.of(data)


def _zip_catalog(z, raw):
    infos = z.infolist()
    _require(0 < len(infos) <= MAX_ENTRIES, 'ZIP_LIMIT')
    entries, seen, prefixes, total = {}, {}, {}, 0
    for info in infos:
        name = info.filename
        plain = name[:-1] if info.is_dir() else name
        _require(info.orig_filename == name and len(plain) <= 512 and
                 all(_safe_part(p) for p in plain.split('/')), 'ZIP_PATH')
        parts = plain.split('/')
        for i in range(1, len(parts)+1):
            prefix = '/'.join(parts[:i])
            _require(prefixes.setdefault(prefix.casefold(), prefix) == prefix, 'ZIP_COLLISION')
        key = plain.casefold()
        _require(key not in seen, 'ZIP_COLLISION')
        seen[key] = info.is_dir()
        kind = stat.S_IFMT(info.external_attr >> 16)
        _require(kind in (0, stat.S_IFDIR if info.is_dir() else stat.S_IFREG) and
                 not info.flag_bits & ~0x080e and
                 info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED), 'ZIP_ENTRY')
        _require(0 <= info.file_size <= MAX_MEMBER and (not info.is_dir() or info.file_size == 0), 'ZIP_LIMIT')
        total += info.file_size
        _require(total <= MAX_TOTAL, 'ZIP_LIMIT')
        if not info.is_dir():
            entries[name] = info
    parents = {p for name in entries for p in ('/'.join(name.casefold().split('/')[:i])
               for i in range(1, len(name.split('/'))))}
    for key, directory in seen.items():
        _require(not directory or key in parents, 'ZIP_MEMBER_SET')
        parts = key.split('/')
        _require(all(seen.get('/'.join(parts[:i]), True) for i in range(1, len(parts))), 'ZIP_COLLISION')
    # No orphan local records or appended/prepended ZIPs. Permit standard
    # 32-bit data descriptors, including the optional signature.
    ordered = sorted(infos, key=lambda i: i.header_offset)
    end = 0
    for info in ordered:
        off = info.header_offset
        _require(off == end and raw[off:off+4] == b'PK\x03\x04' and off+30 <= len(raw), 'ZIP_HIDDEN')
        flags, method = struct.unpack_from('<HH', raw, off+6)
        n, extra = struct.unpack_from('<HH', raw, off+26)
        _require(flags == info.flag_bits and method == info.compress_type, 'ZIP_ENTRY')
        crc, compressed, expanded = struct.unpack_from('<III', raw, off+14)
        _require(flags & 8 or (crc, compressed, expanded) == (info.CRC, info.compress_size, info.file_size), 'ZIP_ENTRY')
        end = off + 30 + n + extra + info.compress_size
        if flags & 8:
            if raw[end:end+4] == b'PK\x07\x08':
                end += 4
            _require(raw[end:end+12] == struct.pack('<III', info.CRC, info.compress_size, info.file_size), 'ZIP_ENTRY')
            end += 12
    _require(end == z.start_dir, 'ZIP_HIDDEN')
    trailer = raw.rfind(b'PK\x05\x06', max(0, len(raw)-65557))
    _require(trailer >= end and trailer+22+len(z.comment) == len(raw), 'ZIP_HIDDEN')
    return entries


def _member(z, entries, name, limit=MAX_MEMBER):
    _require(name in entries, 'ZIP_MEMBER_MISSING')
    info = entries[name]
    _require(info.file_size <= limit, 'ZIP_LIMIT')
    with z.open(info) as stream:
        data = stream.read(info.file_size + 1)
    _require(len(data) == info.file_size, 'ZIP_TRUNCATED')
    return data


def _json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            _require(key not in result, 'JSON_DUPLICATE')
            result[key] = value
        return result
    def nonfinite(_):
        raise AdmissionError('JSON_SCHEMA')
    value = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=pairs, parse_constant=nonfinite)
    # Bound nested inert metadata too, without recursive traversal.
    todo, count = [(value, 0)], 0
    while todo:
        v, depth = todo.pop()
        count += 1
        _require(depth <= 24 and count <= 100000, 'JSON_LIMIT')
        if isinstance(v, dict):
            todo.extend((x, depth+1) for x in v.values())
            _require(all(len(k) <= 512 for k in v), 'JSON_LIMIT')
        elif isinstance(v, list):
            todo.extend((x, depth+1) for x in v)
        else:
            _require(v is None or type(v) in (str, int, bool), 'JSON_SCHEMA')
            _require(not isinstance(v, str) or len(v) <= 16384, 'JSON_LIMIT')
    return value


def _group(op):
    path, kind, option = op.get('file'), op.get('op'), op.get('option')
    _require(isinstance(path, str) and re.fullmatch(r'/[A-Z0-9_]+\.(BIN|SPR)', path), 'PLAN_TARGET')
    if option is not None:
        _require(option in OPTIONS and kind == 'subst' and
                 path in (('/X031.BIN', '/X033.BIN') if option == 'max_growth' else ('/X013.BIN',)), 'PLAN_OPTION')
        return option.upper()
    if kind == 'replace' and re.fullmatch(r'/X5[A-Z0-9_]+\.BIN', path):
        return 'X5_TEXT_FONT'
    groups = {('port', '/X032.BIN'): 'NAME_TABLE', ('port', '/1ST.BIN'): 'JP_SPLASH',
              ('replace', '/NOWLOAD.SPR'): 'JP_SPLASH', ('replace', '/LOGO.SPR'): 'JP_SPLASH',
              ('replace', '/STTL1.SPR'): 'CHAPTER_TITLE'}
    if kind == 'subst' and path in ('/X031.BIN', '/X033.BIN', '/X046.BIN'):
        return 'HAGANE_MP'
    _require((kind, path) in groups, 'PLAN_OPERATION')
    return groups[kind, path]


def _pattern(value):
    _require(isinstance(value, str) and 0 < len(value) <= 8192 and len(value) % 2 == 0 and
             re.fullmatch(r'[0-9a-fA-F]+', value), 'PLAN_PATTERN')
    return bytes.fromhex(value)


@dataclass(frozen=True, slots=True)
class _MemberProof:
    member: str
    sha256: str
    classification: str
    evidence: str


def _rights(name, identity, *, proof=None, bundled=False):
    # A proof is code-owned, bound to exact member bytes. Production has NO
    # bundled allowlist in P1; the public API never accepts proofs or pins.
    classification, evidence = 'UNKNOWN', None
    if proof is not None:
        _require((proof.member, proof.sha256) == (name, identity.sha256) and
                 proof.classification in ('MIT', 'EXCLUDED', 'MIXED', 'UNKNOWN') and
                 isinstance(proof.evidence, str) and bool(proof.evidence.strip()), 'RIGHTS_PENDING')
        classification, evidence = proof.classification, proof.evidence
    allowed = classification == 'MIT' and evidence is not None
    _require(not bundled or allowed, 'RIGHTS_PENDING')
    return MemberRight(name, identity, TAG, RIGHTS_REV, classification,
                       'bundled' if bundled else 'external_local', NOTICE, allowed, evidence)


def _parse_archive(raw, pins):
    asset = [_pinned(raw, pins.asset[0], 'ARCHIVE_MISMATCH')]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        cat = _zip_catalog(z, raw)
        nested = [n for n in cat if n.rsplit('/', 1)[-1].casefold() == 'patchdata.zip']
        _require(len(nested) == 1 and nested[0].endswith('patchdata.zip'), 'ARCHIVE_NESTED')
        inner = _member(z, cat, nested[0], pins.asset[1][0])
        asset.append(_pinned(inner, pins.asset[1], 'NESTED_MISMATCH'))
        _require(z.testzip() is None, 'ZIP_CRC')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        cat = _zip_catalog(z, inner)
        manifest = _member(z, cat, 'manifest.json', MAX_JSON)
        asset.append(_pinned(manifest, pins.asset[2], 'MANIFEST_MISMATCH'))
        man = _json(manifest)
        _require(type(man) is dict and set(man) == {'name', 'version', 'discs', 'prefix_table'} and
                 man['version'] == '1.3.0' and isinstance(man['name'], str) and
                 type(man['discs']) is dict and set(man['discs']) == {'sc1', 'sc2', 'sc3', 'pd'}, 'MANIFEST_SCHEMA')
        table = man['prefix_table']
        _require(type(table) is list and len(table) == 224 and all(x is None or isinstance(x, str) for x in table), 'MANIFEST_SCHEMA')
        referenced = {'manifest.json'}
        for disc in man['discs'].values():
            _require(type(disc) is dict and set(disc) == {'title', 'detect', 'ops'} and
                     type(disc['ops']) is list and 0 < len(disc['ops']) <= 2048, 'MANIFEST_SCHEMA')
            for op in disc['ops']:
                _require(type(op) is dict, 'MANIFEST_SCHEMA')
                # Other scenarios inert: account for referenced archive names,
                # never interpret their byte operations or retain their payloads.
                if op.get('op') == 'replace':
                    _require(isinstance(op.get('data'), str), 'MANIFEST_SCHEMA')
                    referenced.add(op['data'])
                elif op.get('op') == 'x5variant':
                    variants = op.get('by_last_bank')
                    _require(type(variants) is dict and variants and all(isinstance(x, str) for x in variants.values()), 'MANIFEST_SCHEMA')
                    referenced.update(variants.values())
                else:
                    _require(op.get('op') in ('port', 'subst', 'pd_portraits'), 'PLAN_OPERATION')
        _require(set(cat) == referenced, 'ZIP_MEMBER_SET')
        sc = man['discs']['sc1']
        _require(sc['detect'] == '/X5ASPI_1.BIN' and len(sc['ops']) == 99, 'PLAN_COUNT')
        parsed, members = [], {}
        for op in sc['ops']:
            group = _group(op)
            kind, target = op['op'], op['file']
            _require('what' not in op or isinstance(op['what'], str), 'PLAN_FIELDS')
            _require(set(op) <= {'op', 'file', 'what', 'option', 'soft', 'skip_if_same'} |
                     ({'data', 'sha1'} if kind == 'replace' else {'olds', 'new'}), 'PLAN_FIELDS')
            _require(op.get('soft', False) is (kind == 'subst') and
                     op.get('skip_if_same', False) is (kind == 'replace' and group == 'JP_SPLASH'), 'PLAN_FLAGS')
            if kind == 'replace':
                name = 'common/NOWLOAD.SPR' if target == '/NOWLOAD.SPR' else 'sc1' + target
                _require(op.get('data') == name and name not in members, 'PLAN_MEMBER')
                payload = _member(z, cat, name)
                identity = Identity.of(payload)
                declared = op.get('sha1')
                _require((declared is None and group != 'X5_TEXT_FONT') or
                         (isinstance(declared, str) and declared.lower() == identity.sha1), 'MEMBER_SHA1')
                _require(payload, 'PLAN_MEMBER')
                members[name] = _rights(name, identity)
                parsed.append((op, group, name, payload, ()))
            else:
                olds = op.get('olds')
                _require(type(olds) is list and len(olds) == (2 if group in ('NAME_TABLE', 'MAX_GROWTH') else 1), 'PLAN_VARIANTS')
                old, new = tuple(_pattern(x) for x in olds), _pattern(op.get('new'))
                _require(len(set(old)) == len(old) and all(len(x) == len(new) for x in old) and
                         (group != 'NAME_TABLE' or len(new) == 104) and
                         (new not in old or group == 'NAME_TABLE'), 'PLAN_PATTERN')
                parsed.append((op, group, None, new, old))
        seq = ['NAME_TABLE']*3 + ['JP_SPLASH']*2 + ['X5_TEXT_FONT']*82 + ['JP_SPLASH', 'CHAPTER_TITLE'] + [g for g, n in GROUPS[4:] for _ in range(n)]
        _require([r[1] for r in parsed] == seq and Counter(r[1] for r in parsed) == dict(GROUPS) and len(members) == 85, 'PLAN_COUNT')
        targets = [r[0]['file'] for r in parsed if r[1] == 'X5_TEXT_FONT']
        _require(targets == sorted(set(targets)) and '/X5ASPI_1.BIN' in targets, 'PLAN_TARGET')
        for group, expected in (('JP_SPLASH', ['/1ST.BIN', '/NOWLOAD.SPR', '/LOGO.SPR']),
                                ('HAGANE_MP', ['/X031.BIN', '/X033.BIN', '/X046.BIN']),
                                ('MAX_GROWTH', ['/X031.BIN', '/X033.BIN'])):
            _require([r[0]['file'] for r in parsed if r[1] == group] == expected, 'PLAN_TARGET')
        _require(z.testzip() is None, 'ZIP_CRC')
    return tuple(asset), tuple(members.values()), parsed


def _source_witness(cue, pins):
    from saturnrecomp.disc import parse_cue
    cue_data = _read_input(cue, MAX_CUE)
    paths, sequence = [], []
    _require(cue.suffix.lower() == '.cue', 'SOURCE_UNSUPPORTED')
    for line in cue_data.decode('latin-1').splitlines():
        line = line.strip()
        if not line or re.fullmatch(r'(REM|TITLE|PERFORMER)(?: .*)?', line):
            continue
        m = re.fullmatch(r'FILE (?:"([^"]+)"|([^ ]+)) BINARY', line)
        if m:
            name = m[1] or m[2]
            _require(_safe_part(name) and name.lower().endswith('.bin'), 'SOURCE_PATH')
            p = cue.parent / name
            _require(name.casefold() not in [x.name.casefold() for x in paths], 'SOURCE_PATH')
            paths.append(p)
            sequence.append('FILE')
        elif line in ('TRACK 01 MODE1/2352', 'TRACK 02 AUDIO'):
            sequence.append(line)
        elif re.fullmatch(r'INDEX (00|01) \d{2,3}:[0-5]\d:[0-7]\d', line) and int(line[-2:]) < 75:
            sequence.append(line[:8])
        else:
            raise AdmissionError('SOURCE_LAYOUT')
    data_frames, pregap, audio_frames = pins.frames
    a = ['FILE', 'TRACK 01 MODE1/2352', 'INDEX 01']
    b = ['TRACK 02 AUDIO', 'INDEX 00', 'INDEX 01']
    _require(sequence in (a+b, a+['FILE']+b), 'SOURCE_LAYOUT')
    chunks = [pins.frames] if len(paths) == 1 else [(data_frames,), (pregap, audio_frames)]
    identities, sections = [], []
    for path, frames in zip(paths, chunks):
        size = sum(frames)*SECTOR
        _require(_regular(path) == size, 'SOURCE_SIZE')
        whole1, whole256 = hashlib.sha1(), hashlib.sha256()
        with path.open('rb') as stream:
            for count in frames:
                n = count*SECTOR
                h1, h256, remaining = hashlib.sha1(), hashlib.sha256(), n
                while remaining:
                    block = stream.read(min(remaining, 1024**2))
                    _require(block, 'SOURCE_TRUNCATED')
                    remaining -= len(block)
                    h1.update(block); h256.update(block)
                    whole1.update(block); whole256.update(block)
                sections.append(Identity(n, h1.hexdigest(), h256.hexdigest()))
            _require(not stream.read(1), 'SOURCE_DRIFT')
        identities.append(Identity(size, whole1.hexdigest(), whole256.hexdigest()))
    _require(tuple(x.sha256 for x in sections) == pins.track_hashes, 'SOURCE_MISMATCH')
    tracks = parse_cue(str(cue))
    _require(len(tracks) == 2 and
             (tracks[0].number, tracks[0].mode, tracks[0].lba, tracks[0].frames, tracks[0].pregap, tracks[0].file_offset) == (1, 'MODE1/2352', 0, data_frames, 0, 0) and
             (tracks[1].number, tracks[1].mode, tracks[1].lba, tracks[1].frames, tracks[1].pregap, tracks[1].file_offset) == (2, 'AUDIO', data_frames+pregap, audio_frames, pregap, (pregap if len(paths)==2 else data_frames+pregap)*SECTOR) and
             Path(tracks[0].path) == paths[0] and Path(tracks[1].path) == paths[-1], 'SOURCE_LAYOUT')
    return SourceWitness(Identity.of(cue_data), tuple(identities), tuple(sections))


def _ids(manifest):
    return content_id(manifest), data_track_id(manifest), program_candidates_id(manifest)


def _hits(data, value):
    result, start = [], 0
    while (pos := data.find(value, start)) >= 0:
        result.append(pos)
        _require(len(result) <= 512, 'PLAN_MATCH_COUNT')
        start = pos + 1
    return tuple(result)


def _positions(data, group, old, new, enabled):
    matches, present = tuple(_hits(data, x) for x in old), _hits(data, new)
    if group == 'JP_SPLASH':
        _require(not any(matches) and len(present) == 1, 'SPLASH_MISMATCH')
        return present
    if not enabled:
        _require(len(matches[0]) == (2 if group == 'MAX_GROWTH' else 1) and
                 not any(matches[1:]) and not present, 'OPTION_ANCHOR')
        return matches[0]
    found = [(i, p) for i, hits in enumerate(matches) for p in hits]
    _require(len(found) == 1, 'PLAN_MATCH_COUNT')
    i, pos = found[0]
    _require(not present or (group == 'NAME_TABLE' and old[i] == new and present == (pos,)), 'PLAN_ALREADY_OR_MIXED')
    return (pos,)


def _plan_files(parsed, manifest, originals, pins):
    operations, file_ops, intervals, after = [], {}, {}, dict(originals)
    checks = []
    for index, (op, group, member, new, old) in enumerate(parsed):
        target, enabled = op['file'], op.get('option') is None
        _require(target in originals, 'SOURCE_TARGET_MISSING')
        before = originals[target]
        file_ops.setdefault(target, []).append(index)
        ranges = intervals.setdefault(target, [])
        spans = []
        if member is not None:
            _require(len(file_ops[target]) == 1, 'PLAN_OVERLAP')
            ranges.append((0, len(before)))
            if group == 'JP_SPLASH':
                _require(before == new, 'SPLASH_MISMATCH')
                action = 'verify'
            else:
                _require(before != new, 'PLAN_ALREADY_OR_MIXED')
                after[target] = new
                action = 'replace'
        else:
            positions = _positions(before, group, old, new, enabled)
            output = bytearray(after[target])
            action = 'edit' if enabled and group != 'JP_SPLASH' else 'verify'
            for pos in positions:
                end = pos + len(new)
                _require(all(end <= l or pos >= r for l, r in ranges), 'PLAN_OVERLAP')
                ranges.append((pos, end))
                prior = before[pos:end]
                result = new if action == 'edit' else prior
                output[pos:end] = result
                spans.append(Span(pos, len(new), _sha(prior), _sha(result)))
            after[target] = bytes(output)
            checks.append((target, group, old, new, positions, action))
        operations.append(Operation(index, op['op'], group, target, op.get('option'), enabled, action, member, tuple(spans)))
    for target, group, old, new, positions, action in checks:
        result = after[target]
        if action == 'edit':
            _require(_hits(result, new) == positions and not any(_hits(result, v) for v in old if v != new), 'OUTPUT_ANCHOR')
        else:
            _require(_positions(result, group, old, new, group == 'JP_SPLASH') == positions and
                     all(result[p:p+len(new)] == originals[target][p:p+len(new)] for p in positions), 'OUTPUT_ANCHOR')
    files = []
    expected = dict(manifest, files=dict(manifest['files']))
    for target, indices in file_ops.items():
        original, final = originals[target], after[target]
        before_id, after_id = Identity.of(original), Identity.of(final)
        _require(manifest['files'].get(target) == dict(size=before_id.size, sha1=before_id.sha1), 'SOURCE_DRIFT')
        expected['files'][target] = dict(size=after_id.size, sha1=after_id.sha1)
        files.append(FilePlan(target, before_id, after_id, tuple(indices),
                     'X5_STRUCTURE_UNVERIFIED' if target.startswith('/X5') else 'NOT_CHECKED',
                     final if final != original else None))
    _require(len(files) == 91 and sum(f.payload is not None for f in files) == 87 and
             sum(o.enabled for o in operations) == 92 and _ids(expected) == pins.target_ids, 'OUTPUT_MISMATCH')
    return tuple(operations), tuple(files)


def _verify_reader():
    import disc_profile
    from saturnrecomp import disc
    for module, expected in ((disc_profile, '944eeed6607c574c2c8ea76954111e54d6578fda'),
                             (disc, '43309581543738522eba6ca3214a658773b25032')):
        raw = _read_input(Path(module.__file__), 1024**2).replace(b'\r\n', b'\n')
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()
        _require(blob == expected, 'READER_MISMATCH')


def _admit(source_cue, resource_zip, requested_config, legal_use_confirmed, origin, pins):
    _require(legal_use_confirmed is True and origin == 'external_local', 'RIGHTS_PENDING')
    config = _config(requested_config)
    try:
        archive = Path(resource_zip)
        raw = _read_input(archive, pins.asset[0][0])
        asset, rights, parsed = _parse_archive(raw, pins)
        _verify_reader()
        cue = Path(source_cue).absolute()
        witness = _source_witness(cue, pins)
        from saturnrecomp.disc import Disc, manifest
        disc = Disc.__new__(Disc)
        try:
            Disc.__init__(disc, str(cue))
            actual = manifest(disc)
            _require((actual['product'], actual['version']) == pins.header and 'J' in actual['areas'] and
                     _ids(actual) == pins.source_ids, 'SOURCE_MISMATCH')
            records, names = {}, set()
            for r in disc.iso.walk():
                key = unicodedata.normalize('NFC', r.path).casefold()
                _require(key not in names, 'SOURCE_COLLISION')
                names.add(key)
                if not r.is_dir and not disc.is_cdda(r):
                    records[r.path] = r
            _require(set(records) == set(actual['files']), 'SOURCE_DRIFT')
            originals = {}
            for target in dict.fromkeys(row[0]['file'] for row in parsed):
                _require(target in records and target in actual['files'] and 0 < records[target].size <= MAX_MEMBER, 'SOURCE_TARGET_MISSING')
                originals[target] = disc.read_file(records[target])
            operations, files = _plan_files(parsed, actual, originals, pins)
        finally:
            for handle in getattr(disc, '_fh', {}).values():
                handle.close()
        # The two splash members are independently verified original JP bytes.
        # No other exact-member MIT provenance is established in this slice.
        rights = tuple(_rights(r.member, r.identity, proof=_MemberProof(
            r.member, r.identity.sha256, 'EXCLUDED', 'verified_original_jp_splash'))
            if r.member in ('common/NOWLOAD.SPR', 'sc1/LOGO.SPR') else r for r in rights)
        _require(_source_witness(cue, pins) == witness and Identity.of(_read_input(archive, pins.asset[0][0])) == asset[0], 'INPUT_DRIFT')
        return ValidatedResourcePlan(pins.source_ids, pins.target_ids, witness, asset, config, rights, operations, files)
    except AdmissionError:
        raise
    except Exception:
        # Pinned DiscError and codec errors must not leak source filenames.
        raise AdmissionError('INPUT_INVALID') from None


def admit_resource_plan(source_cue, resource_zip, *, legal_use_confirmed,
                        requested_config=None, origin='external_local') -> ValidatedResourcePlan:
    """Fixed v1.3.0 SC1 default only. No caller-supplied pins, IDs or rights proofs.

    Caller supplies the project's pinned saturnrecomp/src on sys.path, as for
    probe.py. No production launch authentication is implied. Source snapshots
    and payload identities must be checked again by the later view consumer.
    """
    return _admit(source_cue, resource_zip, requested_config, legal_use_confirmed, origin, _V130)


def verify_source_witness(source_cue, expected: SourceWitness) -> None:
    """P2 rebinds the exact fixed JP input before using a returned plan.

    This is a repeat byte check, not protected-handle or launch authentication.
    """
    try:
        _verify_reader()
        _require(type(expected) is SourceWitness and
                 _source_witness(Path(source_cue).absolute(), _V130) == expected, 'INPUT_DRIFT')
    except AdmissionError:
        raise
    except Exception:
        raise AdmissionError('INPUT_INVALID') from None
