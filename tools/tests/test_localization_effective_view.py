"""Invented P1 admission + P2 A-tail golden fixture, shared with later P3.

Only test source generates fixtures. No real resource, image or private
operand is used. Both physical expected layouts are independently specified
from invented input sizes; neither reads a candidate descriptor or output.
Python oracle and reader share the R2 reference Mode1 encoder, not an
independent native encoder (P3 supplies that cross-check).

Generate: python -X utf8 -B tools/tests/test_localization_effective_view.py
          --fixture /external/new/invented-directory
"""
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from test_localization_resource_plan import both, fixture, ids, msf, read_manifest, rec, rp, sha
from localization import effective_view as ev
from saturnrecomp.disc import Disc, DiscError, manifest

S, RAW, F = 2048, 2352, 150
GROW, SHRINK, EQUAL, MIXED = '/X5ASPI_1.BIN', '/X5TEST_00.BIN', '/X5TEST_01.BIN', '/X032.BIN'
PREGAP = b''.join(bytes([i%251])*RAW for i in range(150))
PCM = b'\xb8'*RAW+b'\xc9'*RAW
KEEP = '/KEEP.BIN'
ROOT_LBA, ROOT_SIZE = 20, 3*S


def _zip(rows):
    out = io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_STORED) as z:
        for name,data in rows:
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_STORED
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data)
    return out.getvalue()


def invented_inputs():
    before,after,man,members=fixture()
    # Full P1 counts, plus R2's equal/grow/shrink, mixed prefix/tail and KEEP.
    for path,old,new in ((GROW,b'g'*1000,b'G'*2048+b'H'*952),
                         (SHRINK,b's'*3000,b'S'*77),(EQUAL,b'e'*1400,b'E'*1400)):
        before[path],after[path]=old,new
        members['sc1'+path]=new
        next(o for o in man['discs']['sc1']['ops'] if o['file']==path)['sha1']=hashlib.sha1(new).hexdigest()
    before[MIXED]=b'\x09\x00'*64+before[MIXED]+b'unchanged-tail'*23
    after[MIXED]=b'\x09\x00'*64+after[MIXED]+b'unchanged-tail'*23
    return before,after,man,members


def write_image(path, files, extent_table, data_count, combined):
    """Test-only physical oracle builder, never used by P2 allocation/reader."""
    path.mkdir()
    im=bytearray(data_count*S)
    im[:16]=b'SEGA SEGASATURN '
    im[0x20:0x2a]=b'FAKE-00001'
    im[0x2a:0x30]=b'V1.000'
    im[0x40:0x50]=b'J'.ljust(16)
    im[0xe0:0xf8]=struct.pack('>6I',256,0,0,0,0x06004000,0)
    im[15*S:16*S]=b'untouched-system-sector'.ljust(S,b'z')
    pvd=bytearray(S)
    pvd[:7]=b'\x01CD001\x01'
    pvd[80:88]=both(data_count,4)
    pvd[120:124]=both(1,2)
    pvd[124:128]=both(1,2)
    pvd[128:132]=both(S,2)
    pvd[132:140]=both(10,4)
    pvd[140:144]=(18).to_bytes(4,'little')
    pvd[148:152]=(19).to_bytes(4,'big')
    pvd[156:190]=rec(ROOT_LBA,ROOT_SIZE,b'\0',True)
    im[16*S:17*S]=pvd
    im[17*S:17*S+7]=b'\xffCD001\x01'
    im[18*S:18*S+10]=struct.pack('<BBIHBB',1,0,ROOT_LBA,1,0,0)
    im[19*S:19*S+10]=struct.pack('>BBIHBB',1,0,ROOT_LBA,1,0,0)
    root=bytearray(ROOT_SIZE)
    at=0
    def entry(b):
        nonlocal at
        if at%S+len(b)>S:
            at=(at//S+1)*S
        assert at+len(b)<=ROOT_SIZE
        root[at:at+len(b)]=b
        at+=len(b)
    entry(rec(ROOT_LBA,ROOT_SIZE,b'\0',True));entry(rec(ROOT_LBA,ROOT_SIZE,b'\1',True))
    for name,lba in extent_table.items():
        payload=files[name]
        entry(rec(lba,len(payload),(name[1:]+';1').encode('ascii')))
        if name==KEEP:
            im[lba*S:(lba+1)*S]=payload.ljust(S,b'K')
        else:
            im[lba*S:lba*S+len(payload)]=payload
    entry(rec(data_count+150,len(PCM),b'AUDIO.DA;1'))
    im[ROOT_LBA*S:ROOT_LBA*S+ROOT_SIZE]=root
    raw=b''.join(ev.encode_mode1(i+F,bytes(im[i*S:(i+1)*S])) for i in range(data_count))
    (path/'data.bin').write_bytes(raw+(PREGAP+PCM if combined else b''))
    cue='FILE "data.bin" BINARY\n TRACK 01 MODE1/2352\n INDEX 01 00:00:00\n'
    if not combined:
        (path/'audio.bin').write_bytes(PREGAP+PCM)
        cue+='FILE "audio.bin" BINARY\n'
    cue+=f' TRACK 02 AUDIO\n INDEX 00 {msf(data_count if combined else 0)}\n INDEX 01 {msf(data_count+150 if combined else 150)}\n'
    (path/'disc.cue').write_bytes(cue.encode('ascii'))
    return path/'disc.cue', (sha(raw),sha(PREGAP),sha(PCM))


def make_fixture(root):
    root.mkdir()
    before,after,man,members=invented_inputs()
    # Explicit independently specified oracle: all files retain original LBA
    # except GROW; reserve its old sector and SHRINK's second sector as zero.
    names=sorted(before,key=lambda x:(x!='/1ST.BIN',x))
    extents={}
    count=23
    for name in names:
        extents[name]=count
        count+=(len(before[name])+2047)//2048
    target=dict(extents)
    target[GROW]=count
    assert len(after[GROW])==3000 and all(len(after[n])<=((len(before[n])+2047)//2048)*2048 for n in names if n!=GROW)
    combined,tracks=write_image(root/'combined',before,extents,count,True)
    # Same verified raw tracks, independently package as split FILE without re-encoding.
    split=root/'split';split.mkdir()
    raw=(combined.parent/'data.bin').read_bytes()
    (split/'data.bin').write_bytes(raw[:count*RAW]);(split/'audio.bin').write_bytes(raw[count*RAW:])
    (split/'disc.cue').write_text('FILE "data.bin" BINARY\n TRACK 01 MODE1/2352\n INDEX 01 00:00:00\nFILE "audio.bin" BINARY\n TRACK 02 AUDIO\n INDEX 00 00:00:00\n INDEX 01 00:02:00\n',encoding='ascii',newline='\n')
    oracle,_=write_image(root/'oracle',after,target,count+2,True)
    raw_manifest=json.dumps(man,separators=(',',':'),ensure_ascii=True).encode('ascii')
    inner=_zip([('manifest.json',raw_manifest),*members.items()])
    outer=_zip([('release/patchdata.zip',inner),('release/README.txt',b'invented-release')])
    archive=root/'resources.zip';archive.write_bytes(outer)
    pins=rp._Pins(tuple((len(x),sha(x)) for x in (outer,inner,raw_manifest)),ids(read_manifest(combined)),
                  ids(read_manifest(oracle)),('FAKE-00001','V1.000'),(count,150,2),tracks)
    return dict(root=root,combined=combined,split=split/'disc.cue',oracle=oracle,archive=archive,
                pins=pins,before=before,after=after,extents=extents,target=target,count=count)


def admitted(f,layout):
    # The only override is explicit test-scoped invented P1 pins. Production
    # public entry points have no pins/plan/descriptor override arguments.
    with patch.object(rp,'_V130',f['pins']):
        p=rp.admit_resource_plan(f[layout],f['archive'],legal_use_confirmed=True)
        v=ev._build(f[layout],p)
    return p,v


def full_raw(d):
    for lba in range(d.tracks[1].lba+d.tracks[1].frames):
        yield d.raw_sector(lba)[0]


def digest_rows(d):
    h=hashlib.sha256()
    for b in full_raw(d):
        h.update(b)
    return h.hexdigest()


def export_fixture(path):
    """Only invented fixtures; create fresh external directory, no overwrite."""
    root=Path(__file__).resolve().parents[2]
    path=Path(path).resolve()
    if path==root or root in path.parents or path.exists():
        raise ValueError('Choose a new external fixture directory')
    f=make_fixture(path)
    report={}
    for layout in ('combined','split'):
        p,v=admitted(f,layout)
        with v:
            a=v.artifacts;d=a.descriptor
            oracle=Disc(str(f['oracle']))
            try:
                assert manifest(v)==manifest(oracle)
                assert all(x==y for x,y in zip(full_raw(v),full_raw(oracle),strict=True))
                for name,b in (('view.tsv',a.descriptor_bytes),('donor.bin',a.donor),('meta.bin',a.metadata)):
                    (f[layout].parent/name).write_bytes(b)
                rows=[p for p in d.placements if p.name in (GROW,SHRINK,EQUAL,MIXED,KEEP,'/AUDIO.DA')]
                report[layout]=dict(descriptor_size=len(a.descriptor_bytes),descriptor_sha256=a.descriptor_sha256,
                    resource_plan_id=d.resource_plan_id,geometry_id=d.geometry_id,view_id=d.view_id,
                    effective_ids=d.target_ids,source_ids=d.source_ids,geometry=d.geometry,zeros=d.zeros,
                    metadata=d.metadata,donor=[len(a.donor),sha(a.donor)],meta=[len(a.metadata),sha(a.metadata)],
                    selected_records=[(r.name,r.fid,r.record_offset,r.old_fad,r.old_size,r.fad,r.size,r.donor_sector) for r in rows],
                    raw_sectors=d.geometry[5]-F,virtual_raw_sha256=digest_rows(v),
                    source_witness=dict(cue=d.source.cue.sha256,files=[x.sha256 for x in d.source.files],tracks=[x.sha256 for x in d.source.tracks]))
            finally:
                ev._close(oracle)
    report['oracle_sha256']=sha((f['oracle'].parent/'data.bin').read_bytes())
    report['inputs']={str(p.relative_to(path)):sha(p.read_bytes()) for p in sorted(path.rglob('*')) if p.is_file()}
    (path/'fixture-report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='ascii')
    print(json.dumps(report,indent=2,sort_keys=True))


class EffectiveViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.f=make_fixture(Path(cls.tmp.name)/'fixture')
        cls.plan,cls.view=admitted(cls.f,'combined')
        cls.addClassCleanup(cls.view.close)
        cls.a=cls.view.artifacts
        cls.splitplan,cls.splitview=admitted(cls.f,'split')
        cls.addClassCleanup(cls.splitview.close)

    def test_complete_raw_and_logical_oracle(self):
        oracle=Disc(str(self.f['oracle']))
        self.addCleanup(ev._close,oracle)
        self.assertEqual(manifest(self.view),manifest(oracle))
        self.assertEqual(ids(manifest(self.view)),self.plan.target_ids)
        self.assertEqual(tuple((r.path,r.lba,r.size) for r in self.view.iso.walk()),
                         tuple((r.path,r.lba,r.size) for r in oracle.iso.walk()))
        self.assertEqual(len(self.a.descriptor.placements),93)
        self.assertEqual(tuple(p.fid for p in self.a.descriptor.placements),tuple(range(2,95)))
        self.assertEqual(self.a.descriptor.placements[0].name,'/1ST.BIN')
        for v in (self.view,self.splitview):
            self.assertTrue(all(x==y for x,y in zip(full_raw(v),full_raw(oracle),strict=True)))
            self.assertEqual([(t.mode,t.lba,t.frames,t.pregap) for t in v.tracks],
                             [(t.mode,t.lba,t.frames,t.pregap) for t in oracle.tracks])

    def test_placement_and_compact_donor(self):
        d=self.a.descriptor
        old=self.f['count']+F
        self.assertEqual(d.geometry[:6],(old,old+2,old+150,old+152,old+152,old+154))
        rows={r.name:r for r in d.placements}
        self.assertEqual((rows[GROW].fad,rows[GROW].size),(old,3000))
        for name in (SHRINK,EQUAL,MIXED,KEEP):
            self.assertEqual(rows[name].fad,self.f['extents'][name]+F)
        self.assertEqual(rows[KEEP].kind,'keep')
        self.assertEqual(d.zeros,tuple(sorted(((self.f['extents'][GROW]+F,1),(self.f['extents'][SHRINK]+F+1,1)))))
        self.assertEqual(len(self.a.donor),sum(((f.after.size+2047)//2048)*2048 for f in self.plan.files if f.payload is not None))
        self.assertLess(len(self.a.donor),self.f['count']*S)
        for fad,count in d.zeros:
            for i in range(count):
                self.assertEqual(self.view.raw_sector(fad-F+i)[0],ev.encode_mode1(fad+i,bytes(S)))
        self.assertEqual(self.view.read_file(self.view.iso.find(MIXED)),self.f['after'][MIXED])
        self.assertEqual(self.view.read_file(self.view.iso.find(KEEP)),self.f['before'][KEEP])
        self.assertEqual(self.view.raw_sector(rows[KEEP].fad-F)[0],self.view.base.raw_sector(rows[KEEP].old_fad-F)[0])
        with self.assertRaises(DiscError): self.view.raw_sector(-1)
        with self.assertRaises(DiscError): self.view.raw_sector(d.geometry[5]-F)

    def test_domain_and_witness_separation(self):
        a,b=self.a,self.splitview.artifacts
        d,e=a.descriptor,b.descriptor
        self.assertEqual(d.resource_plan_id,self.plan.resource_plan_id)
        self.assertEqual(d.resource_plan_id,e.resource_plan_id)
        self.assertEqual(d.geometry_id,e.geometry_id)
        self.assertNotEqual(d.view_id,e.view_id)
        self.assertNotEqual(d.source,e.source)
        self.assertEqual(d.source.tracks,e.source.tracks)
        self.assertEqual(a.donor,b.donor);self.assertEqual(a.metadata,b.metadata)
        self.assertEqual(ev._parse_descriptor(a.descriptor_bytes,a.descriptor_sha256),d)
        self.assertEqual(ev._parse_descriptor(b.descriptor_bytes,b.descriptor_sha256),e)
        with patch.object(rp,'_V130',self.f['pins']):
            rp.verify_source_witness(self.f['combined'],self.plan.source)
            rp.verify_source_witness(self.f['split'],self.splitplan.source)
            with self.assertRaises(rp.AdmissionError): rp.verify_source_witness(self.f['split'],self.plan.source)
            with self.assertRaises(rp.AdmissionError): ev._build(self.f['split'],self.plan)

    def test_path_determinism_and_no_reallocation(self):
        with tempfile.TemporaryDirectory() as t:
            c=Path(t)/'unicode-\u7e41\u4e2d'
            shutil.copytree(self.f['combined'].parent,c)
            with patch.object(rp,'_V130',self.f['pins']):
                with ev._build(c/'disc.cue',self.plan) as v:
                    self.assertEqual(v.artifacts,self.a)
            with patch.object(ev,'_allocate',side_effect=AssertionError('reader allocated')):
                self.assertEqual(self.view.read_file(self.view.iso.find(GROW)),self.f['after'][GROW])

    def test_actual_public_admission(self):
        with patch.object(rp,'_V130',self.f['pins']):
            with ev.prepare_effective_view(self.f['combined'],self.f['archive'],legal_use_confirmed=True) as v:
                self.assertEqual(v.artifacts,self.a)
            with self.assertRaises(rp.AdmissionError):
                ev.prepare_effective_view(self.f['combined'],self.f['archive'],legal_use_confirmed=False)
        with self.assertRaises(rp.AdmissionError):
            ev.prepare_effective_view(self.f['combined'],self.f['archive'],legal_use_confirmed=True)

    def test_admitted_artifact_snapshot_is_read_only(self):
        # Fresh actual P1/P2 admissions, independent of the shared class views.
        _, combined = admitted(self.f,'combined')
        with combined:
            _, split = admitted(self.f,'split')
            with split:
                for layout,v,other in (('combined',combined,split),('split',split,combined)):
                    a = v.artifacts
                    d = a.descriptor
                    grow = next(p for p in d.placements if p.name==GROW)
                    i = grow.donor_sector*S
                    donor = a.donor[:i]+bytes([a.donor[i]^1])+a.donor[i+1:]
                    meta = a.metadata[:40]+bytes([a.metadata[40]^1])+a.metadata[41:]
                    self.assertNotEqual(rp.Identity.of(donor),d.donor_identity)
                    self.assertNotEqual(rp.Identity.of(meta),d.meta_identity)
                    self.assertNotEqual(other.artifacts.descriptor.view_id,d.view_id)
                    self.assertNotEqual(other.artifacts.descriptor.source,d.source)
                    fads = (grow.fad,166,d.zeros[0][0],
                            next(p.fad for p in d.placements if p.name==KEEP),d.geometry[1],d.geometry[3])
                    before = tuple(v.raw_sector(fad-F)[0] for fad in fads)
                    identity = (a.descriptor_sha256,d.view_id,d.geometry_id)
                    for case,replacement in (('donor',replace(a,donor=donor)),
                                             ('metadata',replace(a,metadata=meta)),
                                             ('other admitted layout',other.artifacts)):
                        with self.subTest(layout=layout,case=case):
                            with self.assertRaises(AttributeError):
                                v.artifacts = replacement
                            self.assertIs(v.artifacts,a)
                            self.assertEqual((v.artifacts.descriptor_sha256,v.artifacts.descriptor.view_id,
                                              v.artifacts.descriptor.geometry_id),identity)
                            self.assertIs(v.artifacts.descriptor,d)
                            self.assertIs(v.artifacts.donor,a.donor)
                            self.assertIs(v.artifacts.metadata,a.metadata)
                            self.assertEqual(tuple(v.raw_sector(fad-F)[0] for fad in fads),before)
                            self.assertEqual(v.read_file(v.iso.find(GROW)),self.f['after'][GROW])
        for v in (combined,split):
            with self.assertRaises(DiscError):
                v.raw_sector(0)

    def test_r1_golden_artifacts_unchanged(self):
        # Compare the actual inputs and admitted artifacts of the existing
        # fixture, without exporting or changing the original golden archive.
        actual = {p.relative_to(self.f['root']).as_posix():sha(p.read_bytes())
                  for p in self.f['root'].rglob('*') if p.is_file()}
        for layout,v in (('combined',self.view),('split',self.splitview)):
            a = v.artifacts
            for name,b in (('view.tsv',a.descriptor_bytes),('donor.bin',a.donor),('meta.bin',a.metadata)):
                actual[f'{layout}/{name}'] = sha(b)
            self.assertEqual(digest_rows(v),actual['oracle/data.bin'])
        # Exact descriptor digest also binds all ordered rows and identities.
        self.assertEqual(actual,{
            'combined/data.bin': '5f8e484bd815381331a960d9008a557e8786f225d5197b802fa09499cc60efcf',
            'combined/disc.cue': '62f2c07830412575942fcf7d3c5748f9f6667e76b8f2148f4c45fa5d7c293478',
            'combined/donor.bin': '0b0b1d02f798ec4d57b857b86504e72e670f270756dc7114aaeae06cd6584f58',
            'combined/meta.bin': 'a62230e5baade47befa70993da21ca61cbfa0b13a300160c9f91220038c56624',
            'combined/view.tsv': '469231bf6c7cddd0a917606dd5c9236aa19f9411c92d446b8ca376911ba5dfba',
            'oracle/data.bin': 'a09edab2f0e0b3dab3b32f2cc45803afbd4c7918f4bca3da808f9b159ccd9c9f',
            'oracle/disc.cue': '539a89cccda0794a07e79c809b86eaaf683aa66a8f142249bab77d8aba001736',
            'resources.zip': '93c15c450cb52650c84998edadb770f1dca5ae1f01361cc199fb5d2426768cb0',
            'split/audio.bin': 'f4b3b9072346ccf6ced1f1797579bfe402bb8ce52d46856b09c9f2efbc882e3b',
            'split/data.bin': 'b106b0ec03ca0734055749777fe8ee409d7dd0d0c5c9cfb163a45a8c01edea57',
            'split/disc.cue': '5e2a2f034c24f902eabc48b91749ded98d5157df82c5e215b202929eb7a38fce',
            'split/donor.bin': '0b0b1d02f798ec4d57b857b86504e72e670f270756dc7114aaeae06cd6584f58',
            'split/meta.bin': 'a62230e5baade47befa70993da21ca61cbfa0b13a300160c9f91220038c56624',
            'split/view.tsv': '5171569662296c7ee681eda396e96ba48fed26ed2b708fd126ab72bbdfb715de',
        })

    def test_source_drift_after_admission(self):
        with tempfile.TemporaryDirectory() as t:
            c=Path(t)/'source';shutil.copytree(self.f['combined'].parent,c)
            file=c/'data.bin'
            b=bytearray(file.read_bytes());b[-1]^=1;file.write_bytes(b)
            with patch.object(rp,'_V130',self.f['pins']):
                with self.assertRaises(rp.AdmissionError): ev._build(c/'disc.cue',self.plan)
            self.assertEqual(file.read_bytes(),b)

    def test_final_witness_failure_does_not_publish(self):
        with tempfile.TemporaryDirectory() as t:
            c=Path(t)/'late';shutil.copytree(self.f['combined'].parent,c)
            checked=[]
            original=rp.verify_source_witness
            def verify(cue,expected):
                checked.append(cue)
                if len(checked)==2:
                    src=c/'data.bin'
                    b=bytearray(src.read_bytes());b[-1]^=1;src.write_bytes(b)
                original(cue,expected)
            with patch.object(rp,'_V130',self.f['pins']), patch.object(rp,'verify_source_witness',side_effect=verify):
                with self.assertRaises(rp.AdmissionError): ev._build(c/'disc.cue',self.plan)
            self.assertEqual(len(checked),2)
            self.assertEqual(sorted(x.name for x in c.iterdir()),['data.bin','disc.cue'])
            self.assertEqual(self.view.artifacts,self.a)
            self.assertEqual(self.view.read_file(self.view.iso.find(GROW)),self.f['after'][GROW])

    def test_payload_and_none_identity_denials(self):
        i=next(i for i,p in enumerate(self.plan.files) if p.payload is not None)
        j=next(i for i,p in enumerate(self.plan.files) if p.payload is None)
        for at,change,code in ((i,dict(payload=b'bad'),'VIEW_PAYLOAD_ID'),
                               (j,dict(after=rp.Identity.of(b'bad')),'VIEW_KEEP_ID'),
                               (i,dict(before=rp.Identity.of(b'bad')),'VIEW_SOURCE_FILE')):
            fs=list(self.plan.files);fs[at]=replace(fs[at],**change)
            with patch.object(rp,'_V130',self.f['pins']):
                with self.assertRaisesRegex(rp.AdmissionError,code): ev._build(self.f['combined'],replace(self.plan,files=tuple(fs)))
        fs=list(self.plan.files);fs[1]=fs[0]
        with patch.object(rp,'_V130',self.f['pins']):
            with self.assertRaisesRegex(rp.AdmissionError,'VIEW_RESOURCE_PLAN'): ev._build(self.f['combined'],replace(self.plan,files=tuple(fs)))

    def deny_descriptor(self,d=None,donor=None,meta=None,raw=None,expected=None):
        a=self.a;d=d or a.descriptor
        donor=a.donor if donor is None else donor;meta=a.metadata if meta is None else meta
        raw=d.canonical_bytes() if raw is None else raw
        base=Disc(str(self.f['combined']))
        try:
            recs,offs,root,pvd=ev._records(base)
            original=ev._check_plan(base,self.plan,recs)
            with self.assertRaises(rp.AdmissionError):
                ev._admit_descriptor(base,self.plan,recs,offs,root,pvd,original,raw,expected or sha(raw),donor,meta)
        finally:
            ev._close(base)

    def test_descriptor_grammar_and_digest_denials(self):
        raw=self.a.descriptor_bytes
        for b in (raw.replace(b'SF3-A-VIEW-3',b'SF3-A-VIEW-9'),raw.replace(b'\n',b'\r\n'),
                  raw+b'\n',raw[:-1],raw.replace(b'geometry ',b'geometry  '),
                  raw.replace(b'base_file 0 ',b'base_file 00 '),raw.replace(b'config ',b'unknown ')):
            self.deny_descriptor(raw=b)
        self.deny_descriptor(expected='0'*64)
        self.deny_descriptor(d=replace(self.a.descriptor,resource_plan_id='0'*64))
        self.deny_descriptor(d=replace(self.a.descriptor,source=self.splitplan.source))

    def test_resealed_geometry_denials(self):
        d=self.a.descriptor
        rows=list(d.placements);i=next(i for i,p in enumerate(rows) if p.name==GROW)
        for change in (dict(fad=rows[i].old_fad),dict(fad=ev.MAX_FAD),dict(donor_sector=0),dict(fid=1),dict(record_offset=0)):
            mutated=rows[:];mutated[i]=replace(rows[i],**change)
            self.deny_descriptor(d=replace(d,placements=tuple(mutated)))
        self.deny_descriptor(d=replace(d,placements=tuple(rows[:-1]+[rows[0]])))
        self.deny_descriptor(d=replace(d,zeros=d.zeros[:-1]))
        self.deny_descriptor(d=replace(d,zeros=d.zeros+((d.geometry[0],1),)))
        self.deny_descriptor(d=replace(d,geometry=(d.geometry[0],ev.MAX_FAD,*d.geometry[2:])))
        self.deny_descriptor(d=replace(d,metadata=d.metadata+((166,0),)))

    def test_resealed_artifact_denials(self):
        a=self.a;d=a.descriptor
        for data in (a.donor[:-1],bytes([a.donor[0]^1])+a.donor[1:],a.donor+bytes(S)):
            self.deny_descriptor(d=replace(d,donor_identity=rp.Identity.of(data)),donor=data)
        self.deny_descriptor(donor=a.donor[:-1])
        self.deny_descriptor(meta=a.metadata[:-1])
        # Alter an actual metadata field outside the permitted dual endian fields.
        b=bytearray(a.metadata);b[40]^=1;b=bytes(b)
        self.deny_descriptor(d=replace(d,meta_identity=rp.Identity.of(b)),meta=b)
        b=bytearray(a.metadata);b[84]^=1;b=bytes(b)
        self.deny_descriptor(d=replace(d,meta_identity=rp.Identity.of(b)),meta=b)

    def test_metadata_bounds_and_unsupported_layout(self):
        # Bounded raw checks reject invalid original records before pinned walk.
        base=Disc(str(self.f['combined']))
        self.addCleanup(ev._close,base)
        pvd=base.read_sectors(16);root=base.read(ROOT_LBA,ROOT_SIZE)
        orig=base.read_sectors
        def mutated_sector(lba,count=1):
            data=bytearray(orig(lba,count))
            if lba==16: data[84]^=1
            return bytes(data)
        with patch.object(base,'read_sectors',side_effect=mutated_sector):
            with self.assertRaisesRegex(rp.AdmissionError,'VIEW_ENDIAN'): ev._records(base)
        for off,value in ((25,0x80),(26,1),(32,0),(1,1)):
            b=bytearray(root);b[68+off]=value
            with patch.object(base,'read',return_value=bytes(b)):
                with self.assertRaises(rp.AdmissionError): ev._records(base)
        with patch.object(base,'read_sectors',side_effect=lambda lba,count=1: bytes(S) if lba==18 else orig(lba,count)):
            with self.assertRaisesRegex(rp.AdmissionError,'VIEW_PATH_TABLE'): ev._records(base)
        self.assertEqual(base.read_sectors(16),pvd)

    def test_mode1_reference_and_bounds(self):
        # Original R2 independently recorded codeword vector: fixed invented
        # all-zero user payload, FAD 173 (vacated sector); SHA filled below.
        b=ev.encode_mode1(173,bytes(S))
        self.assertEqual(sha(b),ZERO173_SHA)
        self.assertEqual(b[:16],b'\0'+b'\xff'*10+b'\0\x00\x02\x23\x01')
        self.assertEqual(b[2068:2076],bytes(8))
        for fad,user in ((149,bytes(S)),(450000,bytes(S)),(150,bytes(S-1))):
            with self.assertRaises(rp.AdmissionError): ev.encode_mode1(fad,user)

    def test_input_immutability(self):
        for layout,p in (('combined',self.plan),('split',self.splitplan)):
            with patch.object(rp,'_V130',self.f['pins']):
                rp.verify_source_witness(self.f[layout],p.source)
        self.assertEqual(sha(self.f['archive'].read_bytes()),self.plan.asset[0].sha256)


ZERO173_SHA='d3dcdbe2ead082c0085a3cf829436d64c12d9f72e6f13a102392206f19d8e541'

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--fixture':
        export_fixture(sys.argv[2])
    else:
        unittest.main()
