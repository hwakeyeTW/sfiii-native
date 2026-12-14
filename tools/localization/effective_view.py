"""Dormant C2-min-A view, SF3-004A-P2. No full image writer or Play entry.

Based on SF3-002E R2's admitted ordered view and independent Python Mode1
reference (shared_view.py c496610f... / raw_sector.py fd6c1d48...). Reuses
P1 final payloads and the pinned Disc/ISO9660/manifest; no TC-Patch source
or resource copied. Only bounded flat-root Mode1/2352 + stored CDDA.
Private helpers accept freshly admitted in-process plans, NOT external plan
objects or caller-supplied pins. Digests/repeated source checks are not
protected handles or launch authentication (P3/#8).
"""
from dataclasses import dataclass
from functools import lru_cache
import copy
import hashlib
from pathlib import Path
import re
import struct

from localization import resource_plan as rp
from disc_profile import content_id, data_track_id, program_candidates_id
from saturnrecomp.disc import Disc, DiscError, ISO9660, manifest

S, RAW, F = 2048, 2352, 150
MAX_FAD = 450000  # exclusive leadout upper bound; two-digit BCD minute
MAX_ROOT = 256   # sectors
MAX_RECORDS = 4096
MAX_DESCRIPTOR = 2 * 1024**2
MAX_DONOR = rp.MAX_TOTAL
SCHEMA = 'SF3-A-VIEW-3'
SEMANTICS = 'mode1-2352-stored-index00-index01-a-tail-zero-edc-ecc-v1'
CONFIG = 'zh-Hant-hagane-on-optins-off'
AdmissionError = rp.AdmissionError


def require(ok, code):
    if not ok:
        raise AdmissionError(code)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ids(m):
    return content_id(m), data_track_id(m), program_candidates_id(m)


def sectors(n):
    return (n + S - 1) // S


def dual(n, width=4):
    return n.to_bytes(width, 'little') + n.to_bytes(width, 'big')


def dual_read(b, off, width=4):
    x = int.from_bytes(b[off:off+width], 'little')
    require(b[off:off+2*width] == dual(x, width), 'VIEW_ENDIAN')
    return x


# SF3-002E R2 independent weighted-polynomial arithmetic, not the native
# Ecc.Encode recurrence. Cache only numerical field products, never sectors.
@lru_cache(maxsize=65536)
def _mul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = (a << 1) ^ (0x11d if a & 128 else 0)
        b >>= 1
    return r


@lru_cache(maxsize=4)
def _powers(n):
    w = [1]
    for _ in range(n):
        w.append(_mul(w[-1], 2))
    return tuple(w)


_INV3 = next(i for i in range(1, 256) if _mul(i, 3) == 1)


def encode_mode1(fad, user):
    """2352-byte Mode1 codeword for the effective FAD; reserved bytes zero."""
    require(type(fad) is int and F <= fad < MAX_FAD and len(user) == S, 'VIEW_SECTOR')
    s = bytearray(RAW)
    s[1:11] = b'\xff'*10
    def bcd(n):
        return (n//10)*16+n%10
    s[12:16] = bytes((bcd(fad//4500), bcd(fad//75%60), bcd(fad%75), 1))
    s[16:2064] = user
    e = 0
    for x in s[:2064]:
        e ^= x
        for _ in range(8):
            e = (e >> 1) ^ (0xd8018001 if e & 1 else 0)
    struct.pack_into('<I', s, 2064, e)
    for majors, minors, dst, diagonal in ((86, 24, 2076, False), (52, 43, 2248, True)):
        w = _powers(minors+1)
        for ma in range(majors):
            total = weighted = 0
            for mi in range(minors):
                off = ((ma//2)*86+(ma&1)+mi*88)%2236 if diagonal else mi*86+ma
                x = s[12+off]
                total ^= x
                weighted ^= _mul(x, w[minors-mi+1])
            a = _mul(weighted ^ total, _INV3)
            s[dst+ma], s[dst+majors+ma] = a, a ^ total
    return bytes(s)


@dataclass(frozen=True, slots=True)
class Placement:
    name: str  # absolute logical path; no whitespace or escape
    fid: int   # guest FID: dot=0, dotdot=1, first file=2 (R2 CD Block)
    record_offset: int  # bytes in original flat root
    kind: str  # keep, replace, audio
    old_fad: int
    old_size: int
    fad: int
    size: int
    donor_sector: int | None  # zero-based 2048-byte donor.bin offset
    before_sha256: str
    after_sha256: str


@dataclass(frozen=True, slots=True)
class Descriptor:
    resource_plan_id: str
    source_ids: tuple[str, str, str]
    target_ids: tuple[str, str, str]
    source: rp.SourceWitness
    # old data end, effective data end, old/effective INDEX01, old/effective
    # leadout, root FAD, root sector count. Ends exclusive, all addresses FAD.
    geometry: tuple[int, ...]
    placements: tuple[Placement, ...]
    zeros: tuple[tuple[int, int], ...]  # FAD,count; sorted by FAD
    metadata: tuple[tuple[int, int], ...]  # FAD,2048-byte meta.bin sector
    donor_identity: rp.Identity
    meta_identity: rp.Identity

    def _geometry_rows(self, include_hashes=True):
        rows = ['geometry ' + ' '.join(map(str, self.geometry))]
        for p in self.placements:
            fields = (p.name, p.fid, p.record_offset, p.kind, p.old_fad, p.old_size,
                      p.fad, p.size, '-' if p.donor_sector is None else p.donor_sector,
                      p.before_sha256, p.after_sha256)
            rows.append('record ' + ' '.join(map(str, fields if include_hashes else fields[:-2])))
        rows += [f'zero {a} {n}' for a, n in self.zeros]
        rows += [f'meta {a} {n}' for a, n in self.metadata]
        return rows

    @property
    def geometry_id(self):
        return sha(_lines(['SF3-GEOMETRY-1', SCHEMA, SEMANTICS, *self._geometry_rows(False)]))

    def _body(self):
        def ident(label, x):
            return f'{label} {x.size} {x.sha1} {x.sha256}'
        return [SCHEMA, 'semantics '+SEMANTICS, 'config '+CONFIG,
                'resource_plan_id '+self.resource_plan_id,
                'source_ids '+' '.join(self.source_ids), 'target_ids '+' '.join(self.target_ids),
                ident('cue', self.source.cue),
                *(ident(f'base_file {i}', x) for i, x in enumerate(self.source.files)),
                *(ident('track '+k, x) for k, x in zip(('data', 'pregap', 'pcm'), self.source.tracks)),
                *self._geometry_rows(), ident('artifact donor.bin', self.donor_identity),
                ident('artifact meta.bin', self.meta_identity), 'geometry_id '+self.geometry_id]

    @property
    def view_id(self):
        return sha(_lines(['SF3-VIEW-1', *self._body()]))

    def canonical_bytes(self):
        return _lines([*self._body(), 'view_id '+self.view_id])


@dataclass(frozen=True, slots=True)
class ViewArtifacts:
    descriptor: Descriptor
    descriptor_bytes: bytes
    donor: bytes  # packed 2048-byte user sectors, no donor ISO / CUE
    metadata: bytes

    @property
    def descriptor_sha256(self):
        return sha(self.descriptor_bytes)


def _lines(rows):
    return ('\n'.join(rows)+'\n').encode('ascii')


def _uint(s, limit=0x7fffffff):
    require(re.fullmatch(r'0|[1-9][0-9]{0,9}', s) is not None, 'VIEW_NUMBER')
    n = int(s)
    require(n <= limit, 'VIEW_LIMIT')
    return n


def _digest(s, length=64):
    require(re.fullmatch(f'[0-9a-f]{{{length}}}', s) is not None, 'VIEW_DIGEST')
    return s


def _identity(tokens):
    require(len(tokens) == 3, 'VIEW_DESCRIPTOR')
    return rp.Identity(_uint(tokens[0]), _digest(tokens[1], 40), _digest(tokens[2]))


def _name(s):
    require(re.fullmatch(r'/[A-Z0-9_][A-Z0-9_.]{0,62}', s) is not None and
            rp._safe_part(s[1:]), 'VIEW_NAME')
    return s


def _parse_descriptor(raw, expected_sha):
    """Strict byte grammar. Parsing/self-hash alone never authenticates a view."""
    require(type(raw) is bytes and 0 < len(raw) <= MAX_DESCRIPTOR and
            sha(raw) == expected_sha, 'VIEW_DESCRIPTOR_DIGEST')
    try:
        lines = raw.decode('ascii').split('\n')
    except UnicodeError:
        raise AdmissionError('VIEW_DESCRIPTOR') from None
    require(lines[-1] == '' and all(x and x == ' '.join(x.split()) for x in lines[:-1]),
            'VIEW_DESCRIPTOR')
    rows = [x.split(' ') for x in lines[:-1]]
    pos = 0
    def take(key, n):
        nonlocal pos
        require(pos < len(rows) and rows[pos][0] == key and len(rows[pos]) == n+1,
                'VIEW_DESCRIPTOR')
        row = rows[pos][1:]
        pos += 1
        return row
    def peek(key):
        return pos < len(rows) and rows[pos][0] == key
    take(SCHEMA, 0)
    require(take('semantics', 1) == [SEMANTICS] and take('config', 1) == [CONFIG], 'VIEW_SCHEMA')
    resource = _digest(take('resource_plan_id', 1)[0])
    source_ids = tuple(map(_digest, take('source_ids', 3)))
    target_ids = tuple(map(_digest, take('target_ids', 3)))
    cue = _identity(take('cue', 3))
    files = []
    while peek('base_file'):
        row = take('base_file', 4)
        require(len(files) < 2 and _uint(row[0]) == len(files), 'VIEW_DESCRIPTOR')
        files.append(_identity(row[1:]))
    require(1 <= len(files) <= 2, 'VIEW_DESCRIPTOR')
    tracks = []
    for name in ('data', 'pregap', 'pcm'):
        row = take('track', 4)
        require(row[0] == name, 'VIEW_DESCRIPTOR')
        tracks.append(_identity(row[1:]))
    geometry = tuple(map(_uint, take('geometry', 8)))
    placements, zeros, metadata = [], [], []
    while peek('record'):
        t = take('record', 11)
        require(len(placements) < MAX_RECORDS and t[3] in ('keep', 'replace', 'audio'), 'VIEW_DESCRIPTOR')
        placements.append(Placement(_name(t[0]), _uint(t[1]), _uint(t[2]), t[3],
            *map(_uint, t[4:8]), None if t[8]=='-' else _uint(t[8]), _digest(t[9]), _digest(t[10])))
    while peek('zero'):
        require(len(zeros) < MAX_RECORDS, 'VIEW_LIMIT')
        zeros.append(tuple(map(_uint, take('zero', 2))))
    while peek('meta'):
        require(len(metadata) <= MAX_ROOT, 'VIEW_LIMIT')
        metadata.append(tuple(map(_uint, take('meta', 2))))
    def artifact(name):
        row = take('artifact', 4)
        require(row[0] == name, 'VIEW_DESCRIPTOR')
        return _identity(row[1:])
    donor, meta = artifact('donor.bin'), artifact('meta.bin')
    g = _digest(take('geometry_id', 1)[0])
    v = _digest(take('view_id', 1)[0])
    result = Descriptor(resource, source_ids, target_ids, rp.SourceWitness(cue, tuple(files), tuple(tracks)),
                        geometry, tuple(placements), tuple(zeros), tuple(metadata), donor, meta)
    require(pos == len(rows) and result.geometry_id == g and result.view_id == v and
            result.canonical_bytes() == raw, 'VIEW_DESCRIPTOR_ID')
    return result


def _close(d):
    for f in getattr(d, '_fh', {}).values():
        f.close()
    getattr(d, '_fh', {}).clear()


def _extent(r, end, reserved_end):
    require(0 < r.size <= rp.MAX_MEMBER and reserved_end <= r.lba and
            r.lba+sectors(r.size) <= end, 'VIEW_EXTENT')
    return (r.lba+F, r.lba+F+sectors(r.size))


def _nonoverlap(intervals):
    prev = -1
    for a, b in sorted(intervals):
        require(prev <= a < b, 'VIEW_OVERLAP')
        prev = b


def _records(d):
    """Pinned listdir is authoritative. Bounded raw checks locate metadata
    fields and reject unsupported flat-root formats before manifest walks.
    No independent ISO path tree or writer.
    """
    end = d.data.frames
    require(d.data.mode == 'MODE1/2352' and len(d.tracks) == 2 and
            d.tracks[1].is_audio and 18 < end and end+F < MAX_FAD, 'VIEW_LAYOUT')
    a = d.tracks[1]
    require(a.pregap > 0 and a.frames > 0 and a.lba == end+a.pregap and
            a.lba+a.frames+F <= MAX_FAD, 'VIEW_LAYOUT')
    pvd = d.read_sectors(16)
    require(pvd[:7] == b'\x01CD001\x01' and d.read_sectors(17)[:7] == b'\xffCD001\x01' and
            dual_read(pvd, 80) == end and dual_read(pvd, 128, 2) == S, 'VIEW_PVD')
    root = d.iso.root
    require(pvd[156] == 34 and pvd[157] == 0 and pvd[181:184] == b'\x02\0\0' and
            dual_read(pvd, 158) == root.lba and dual_read(pvd, 166) == root.size and
            dual_read(pvd,184,2)==1 and pvd[188:190]==b'\x01\0' and
            0 < root.size <= MAX_ROOT*S and root.size % S == 0 and
            root.lba >= 18 and root.lba+sectors(root.size) <= end, 'VIEW_ROOT')
    # Root-only ISO path table; one or two copies per endian. No relocation.
    pt_size = dual_read(pvd, 132)
    require(pt_size == 10, 'VIEW_PATH_TABLE')
    intervals = [(0, 18), (root.lba, root.lba+sectors(root.size))]
    for off, endian, optional in ((140,'little',False),(144,'little',True),
                                  (148,'big',False),(152,'big',True)):
        lba = int.from_bytes(pvd[off:off+4], endian)
        if optional and lba == 0:
            continue
        require(18 <= lba < end, 'VIEW_PATH_TABLE')
        expected = b'\x01\0'+root.lba.to_bytes(4,endian)+(1).to_bytes(2,endian)+b'\0\0'
        table = d.read_sectors(lba)
        require(table[:10] == expected and not any(table[10:]), 'VIEW_PATH_TABLE')
        intervals.append((lba,lba+1))
    _nonoverlap(intervals)
    reserved_end = max(b for _, b in intervals)
    raw = d.read(root.lba, root.size)
    offsets, entries, pos = [], [], 0
    while pos < len(raw):
        boundary = (pos//S+1)*S
        if not raw[pos]:
            require(not any(raw[pos:boundary]), 'VIEW_ROOT_PADDING')
            pos = boundary
            continue
        n = raw[pos]
        r = raw[pos:pos+n]
        require(len(entries) < MAX_RECORDS+2 and n >= 34 and pos+n <= boundary and
                r[32] > 0 and n == 33+r[32]+(1-r[32]%2) and r[1] == 0 and
                r[26:28] == b'\0\0' and dual_read(r,28,2)==1, 'VIEW_RECORD')
        name = r[33:33+r[32]]
        require(len(name)%2 or r[-1]==0, 'VIEW_RECORD')
        require(r[25] == (2 if len(entries)<2 else 0), 'VIEW_RECORD')
        lba, size = dual_read(r,2), dual_read(r,10)
        if len(entries)<2:
            require(name == bytes([len(entries)]) and (lba,size)==(root.lba,root.size), 'VIEW_DOT')
        else:
            require(name.endswith(b';1'), 'VIEW_NAME')
            _name('/'+name[:-2].decode('ascii'))
            offsets.append(pos)
        entries.append((name,lba,size))
        pos += n
    recs = tuple(d.iso.listdir(root))
    require(len(entries)==len(recs)+2 and 1<len(recs)<=MAX_RECORDS and
            len({r.path.casefold() for r in recs})==len(recs), 'VIEW_RECORD')
    audio = []
    used = []
    total = 0
    for r,(name,lba,size) in zip(recs,entries[2:]):
        require(not r.is_dir and not r.unit and not r.gap and r.xa_attr is None and
                (name,lba,size)==((r.name+';1').encode('ascii'),r.lba,r.size), 'VIEW_RECORD')
        if d.is_cdda(r):
            require((r.lba,r.size)==(a.lba,a.frames*RAW), 'VIEW_CDDA')
            audio.append(r)
        else:
            used.append(_extent(r,end,reserved_end))
            total += r.size
    require(len(audio)==1 and total<=rp.MAX_TOTAL, 'VIEW_INVENTORY')
    _nonoverlap(used)
    return recs, tuple(offsets), raw, pvd


def _check_plan(base, plan, recs):
    require(type(plan) is rp.ValidatedResourcePlan and plan.schema==rp.SCHEMA and
            plan.transform==rp.TRANSFORM and plan.config==rp.DEFAULTS and
            len(plan.operations)==99 and len(plan.files)==91 and len(plan.rights)==85 and
            not any(r.allowed_distribution or r.origin!='external_local' for r in plan.rights), 'VIEW_RESOURCE_PLAN')
    names = {r.path:r for r in recs if not base.is_cdda(r)}
    actual = manifest(base)
    require(ids(actual)==plan.source_ids and set(actual['files'])==set(names), 'VIEW_SOURCE_IDS')
    require(tuple(o.index for o in plan.operations)==tuple(range(99)), 'VIEW_RESOURCE_PLAN')
    expected = {}
    for o in plan.operations:
        expected.setdefault(o.target, []).append(o.index)
    require(tuple(f.target for f in plan.files)==tuple(expected) and len(expected)==91 and
            sum(f.payload is not None for f in plan.files)==87, 'VIEW_RESOURCE_PLAN')
    original = {}
    by_name = {f.target:f for f in plan.files}
    for r in recs:
        if base.is_cdda(r):
            original[r.path] = plan.source.tracks[2]
            continue
        before = rp.Identity.of(base.read_file(r))
        require(actual['files'][r.path]==dict(size=before.size,sha1=before.sha1), 'VIEW_SOURCE_DRIFT')
        original[r.path] = before
        f = by_name.get(r.path)
        if f is None:
            continue
        require(f.before==before and f.operations==tuple(expected[f.target]) and f.byte_status=='VERIFIED', 'VIEW_SOURCE_FILE')
        if f.payload is None:
            require(f.before==f.after, 'VIEW_KEEP_ID')
        else:
            require(type(f.payload) is bytes and 0<len(f.payload)<=rp.MAX_MEMBER and
                    rp.Identity.of(f.payload)==f.after and f.before!=f.after, 'VIEW_PAYLOAD_ID')
    require(set(expected)<=set(names), 'VIEW_RESOURCE_PLAN')
    return original


def _allocate(base, plan, recs, offsets, root, pvd, original):
    """The ONLY placement decision. P1 file order determines donor and tail
    append order; root FID order determines descriptor record rows.
    """
    old = base.data.frames+F
    end = old
    donor = bytearray()
    changed = {}
    zeros = []
    by_name = {r.path:r for r in recs}
    for f in plan.files:
        if f.payload is None:
            continue
        r = by_name[f.target]
        start, on, nn = r.lba+F, sectors(r.size), sectors(f.after.size)
        target = start if nn<=on else end
        if nn>on:
            end += nn
            zeros.append((start,on))
        elif nn<on:
            zeros.append((start+nn,on-nn))
        require(end+base.tracks[1].pregap+base.tracks[1].frames<=MAX_FAD and
                len(donor)+nn*S<=MAX_DONOR, 'VIEW_LIMIT')
        changed[f.target] = (target, f.after.size, len(donor)//S, f.after.sha256)
        donor.extend(f.payload.ljust(nn*S,b'\0'))
    audio = base.tracks[1]
    oa = audio.lba+F
    na = oa+end-old
    geometry = (old,end,oa,na,oa+audio.frames,na+audio.frames,base.iso.root.lba+F,sectors(base.iso.root.size))
    new_root, new_pvd = bytearray(root), bytearray(pvd)
    new_pvd[80:88] = dual(end-F)
    placements = []
    for fid,(r,offset) in enumerate(zip(recs,offsets),2):
        digest = original[r.path].sha256
        if base.is_cdda(r):
            kind,target,size,at,after = 'audio',na,r.size,None,digest
        elif r.path in changed:
            kind = 'replace'
            target,size,at,after = changed[r.path]
        else:
            kind,target,size,at,after = 'keep',r.lba+F,r.size,None,digest
        placements.append(Placement(r.path,fid,offset,kind,r.lba+F,r.size,target,size,at,digest,after))
        new_root[offset+2:offset+10] = dual(target-F)
        new_root[offset+10:offset+18] = dual(size)
    metadata = bytearray()
    meta_rows = []
    def add(fad,before,after):
        if before!=after:
            meta_rows.append((fad,len(metadata)//S))
            metadata.extend(after)
    add(166,pvd,new_pvd)
    for i in range(geometry[-1]):
        add(geometry[-2]+i,root[i*S:(i+1)*S],new_root[i*S:(i+1)*S])
    donor, metadata = bytes(donor), bytes(metadata)
    desc = Descriptor(plan.resource_plan_id,plan.source_ids,plan.target_ids,plan.source,geometry,
                      tuple(placements),tuple(sorted(zeros)),tuple(meta_rows),rp.Identity.of(donor),rp.Identity.of(metadata))
    return ViewArtifacts(desc,desc.canonical_bytes(),donor,metadata)


class _EffectiveDisc(Disc):
    """Internal admitted reader; only raw-sector source selection differs.
    Use a context manager; P2 does not expose arbitrary descriptor mount.
    """
    def __init__(self, base, artifacts):
        self.base, self._artifacts = base, artifacts
        self.tracks = copy.deepcopy(base.tracks)
        self.data = self.tracks[0]
        g = artifacts.descriptor.geometry
        self.data.frames = g[1]-F
        self.tracks[1].lba = g[3]-F
        self.ip = base.ip
        self._fh = {}
        self._metadata = dict(artifacts.descriptor.metadata)
        self._changes = tuple(p for p in artifacts.descriptor.placements if p.kind=='replace')
        self._closed = False
        self.iso = ISO9660(self)

    @property
    def artifacts(self):
        """The admitted snapshot; the public reference cannot be replaced."""
        return self._artifacts

    def raw_sector(self,lba):
        a = self._artifacts
        old,end,_,_,_,lead,*_ = a.descriptor.geometry
        if self._closed or type(lba) is not int:
            raise DiscError('outside effective view')
        fad = lba+F
        if not F<=fad<lead:
            raise DiscError('outside effective view')
        def encoded(b):
            return encode_mode1(fad,b),self.data
        if fad in self._metadata:
            i=self._metadata[fad]*S
            return encoded(a.metadata[i:i+S])
        for p in self._changes:
            if p.fad<=fad<p.fad+sectors(p.size):
                i=(p.donor_sector+fad-p.fad)*S
                return encoded(a.donor[i:i+S])
        for at,n in a.descriptor.zeros:
            if at<=fad<at+n:
                return encoded(bytes(S))
        try:
            if fad>=end:
                b,_=self.base.raw_sector(lba-(end-old))
                t=self.tracks[1]
            elif fad<old:
                b,_=self.base.raw_sector(lba)
                t=self.data
            else:
                raise DiscError('unmapped effective sector')
        except OSError:
            raise DiscError('effective source read failed') from None
        if len(b)!=RAW:
            raise DiscError('short effective sector')
        return b,t

    def close(self):
        self._closed=True
        _close(self.base)

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()


def _admit_descriptor(base, plan, recs, offsets, root, pvd, original, raw, expected_sha, donor, meta):
    """Validate bindings/coverage and actual bytes, NOT another allocator.
    Internal only, called after P1 admission and source rebind.
    """
    d = _parse_descriptor(raw,expected_sha)
    require((d.resource_plan_id,d.source_ids,d.target_ids,d.source)==
            (plan.resource_plan_id,plan.source_ids,plan.target_ids,plan.source), 'VIEW_PLAN_BINDING')
    require(type(donor) is bytes and type(meta) is bytes and len(donor)<=MAX_DONOR and
            len(meta)<=(MAX_ROOT+1)*S and len(donor)%S==len(meta)%S==0 and
            rp.Identity.of(donor)==d.donor_identity and rp.Identity.of(meta)==d.meta_identity, 'VIEW_ARTIFACT')
    old,end,oa,na,ol,nl,rf,rn = d.geometry
    audio=base.tracks[1]
    require((old,oa,ol,rf,rn)==(base.data.frames+F,audio.lba+F,audio.lba+F+audio.frames,
            base.iso.root.lba+F,sectors(base.iso.root.size)) and old<=end<MAX_FAD and
            na==oa+end-old and nl==ol+end-old<=MAX_FAD, 'VIEW_GEOMETRY')
    require(len(d.placements)==len(recs), 'VIEW_RECORD')
    by_name={f.target:f for f in plan.files}
    replace_rows={}
    zeros=[]
    occupied=[]
    # Verify actual rows against exact source inventory and final P1 snapshots.
    for fid,(p,r,offset) in enumerate(zip(d.placements,recs,offsets),2):
        require((p.name,p.fid,p.record_offset,p.old_fad,p.old_size,p.before_sha256)==
                (r.path,fid,offset,r.lba+F,r.size,original[r.path].sha256), 'VIEW_RECORD')
        f=by_name.get(p.name)
        if base.is_cdda(r):
            require((p.kind,p.fad,p.size,p.donor_sector,p.after_sha256)==
                    ('audio',na,r.size,None,p.before_sha256), 'VIEW_CDDA')
            continue
        if f is None or f.payload is None:
            require((p.kind,p.fad,p.size,p.donor_sector,p.after_sha256)==
                    ('keep',p.old_fad,p.old_size,None,p.before_sha256), 'VIEW_KEEP')
        else:
            require(p.kind=='replace' and p.donor_sector is not None and
                    (p.size,p.after_sha256)==(f.after.size,f.after.sha256), 'VIEW_PAYLOAD_ID')
            on,nn=sectors(p.old_size),sectors(p.size)
            require((p.fad==p.old_fad if nn<=on else p.fad>=old), 'VIEW_PLACEMENT')
            if nn>on:
                zeros.append((p.old_fad,on))
            elif nn<on:
                zeros.append((p.old_fad+nn,on-nn))
            begin=p.donor_sector*S
            finish=begin+nn*S
            require(finish<=len(donor) and donor[begin:begin+p.size]==f.payload and
                    not any(donor[begin+p.size:finish]), 'VIEW_DONOR')
            replace_rows[p.name]=p
        require(F<=p.fad<p.fad+sectors(p.size)<=end, 'VIEW_EXTENT')
        occupied.append((p.fad,p.fad+sectors(p.size)))
    require(d.zeros==tuple(sorted(zeros)), 'VIEW_ZERO')
    occupied.extend((at,at+n) for at,n in d.zeros)
    _nonoverlap(occupied)
    # Sequence/coverage proof, not choosing addresses. No unused donor bytes,
    # holes in append suffix, or alternate ordering of P1 file rows.
    donor_at,tail_at=0,old
    for f in plan.files:
        if f.payload is None:
            continue
        p=replace_rows[f.target]
        n=sectors(p.size)
        require(p.donor_sector==donor_at, 'VIEW_DONOR_ORDER')
        donor_at+=n
        if p.fad>=old:
            require(p.fad==tail_at, 'VIEW_TAIL_ORDER')
            tail_at+=n
    require(donor_at*S==len(donor) and tail_at==end, 'VIEW_COVERAGE')
    # Metadata rows must be exactly the necessary changed PVD/root sectors.
    require(tuple(sorted(d.metadata))==d.metadata and len({a for a,_ in d.metadata})==len(d.metadata) and
            tuple(i for _,i in d.metadata)==tuple(range(len(meta)//S)), 'VIEW_METADATA')
    m={a:meta[i*S:(i+1)*S] for a,i in d.metadata}
    require(set(m)<=({166}|set(range(rf,rf+rn))), 'VIEW_METADATA')
    new_pvd=m.get(166,pvd)
    new_root=b''.join(m.get(rf+i,root[i*S:(i+1)*S]) for i in range(rn))
    require((166 in m)==(new_pvd!=pvd) and new_pvd[:80]==pvd[:80] and
            new_pvd[88:]==pvd[88:] and dual_read(new_pvd,80)==end-F, 'VIEW_METADATA')
    allowed=set()
    for p in d.placements:
        off=p.record_offset
        require(dual_read(new_root,off+2)==p.fad-F and dual_read(new_root,off+10)==p.size, 'VIEW_METADATA')
        allowed.update(range(off+2,off+18))
    require(all(x==y or i in allowed for i,(x,y) in enumerate(zip(root,new_root))) and
            all((rf+i in m)==(root[i*S:(i+1)*S]!=new_root[i*S:(i+1)*S]) for i in range(rn)), 'VIEW_METADATA')
    artifacts=ViewArtifacts(d,raw,donor,meta)
    view=_EffectiveDisc(base,artifacts)
    vr,vo,_,_=_records(view)
    require(vo==offsets and tuple((r.path,r.lba+F,r.size) for r in vr)==
            tuple((p.name,p.fad,p.size) for p in d.placements), 'VIEW_FID')
    for r,p in zip(vr,d.placements):
        if p.kind!='audio':
            require(sha(view.read_file(r))==p.after_sha256, 'VIEW_OUTPUT')
    require(ids(manifest(view))==plan.target_ids, 'VIEW_TARGET_IDS')
    return view


def _build(source_cue, plan):
    # Trusted in-process boundary only. Public API below always performs P1
    # admission first. Test fixture pins live in the test module, not here.
    base=Disc.__new__(Disc)
    try:
        cue=Path(source_cue).absolute()
        rp.verify_source_witness(cue,plan.source)
        Disc.__init__(base,str(cue))
        recs,offsets,root,pvd=_records(base)
        original=_check_plan(base,plan,recs)
        a=_allocate(base,plan,recs,offsets,root,pvd,original)
        v=_admit_descriptor(base,plan,recs,offsets,root,pvd,original,
                            a.descriptor_bytes,a.descriptor_sha256,a.donor,a.metadata)
        rp.verify_source_witness(cue,plan.source)
        return v
    except AdmissionError:
        _close(base)
        raise
    except Exception:
        _close(base)
        raise AdmissionError('VIEW_INPUT_INVALID') from None


def prepare_effective_view(source_cue, resource_zip, *, legal_use_confirmed,
                           requested_config=None, origin='external_local'):
    """Return a verified, context-managed read-only Python view. No writes,
    persistent active receipt, arbitrary caller plan, or Play authorization.
    P3 may consume the canonical artifact bytes only through its own verified
    launch boundary; P2 repeat checks do not protect against later mutation.
    """
    plan=rp.admit_resource_plan(source_cue,resource_zip,legal_use_confirmed=legal_use_confirmed,
                                requested_config=requested_config,origin=origin)
    return _build(source_cue,plan)
