"""Pair immutable native autosaves with their exact completion-time ledger copy.

Only checkpoints with no unsettled new workshop admissions are eligible.
This export is explicit; it is not a general-purpose save/load background host.
"""
import json,struct,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from native_trials import hash_file,loadstate,bank,word,SAVES
from campaign_trucks import OUT,dump,field
from shadow_city_accounts import SIZE,load_ledger,save_ledger
from service_fleet import encode
from save_ledger_snapshot import META,LENGTHS,STRIDE

SUFFIXES=('.city-trucks.json','.reserve-trucks.json','.service-trucks.json','.repair-claims.json','.checkpoint.json')

def archive_path(save,sha):
    assert len(sha)==64 and all(c in '0123456789abcdef' for c in sha)
    return OUT/'checkpoints'/save.parent.name/sha/'game.sav'

def matching_save(save):
    """Select the published books belonging to the bytes the game loaded."""
    save=Path(save).resolve();sha=hash_file(save)
    archived=archive_path(save,sha)
    if archived.exists():
        assert not (archived.parent/'ambiguous').exists(),'Conflicting book versions for identical native save; load an unambiguous checkpoint'
        assert hash_file(archived)==sha
        marker=json.loads(archived.with_suffix(SUFFIXES[-1]).read_bytes())
        assert marker['save_sha256']==sha
        return archived
    return save

def same_books(first,second):
    for suffix,fields in zip(SUFFIXES,(
        ('fields','rows'),('rows_hex',),('rows',),('depots',),(),
    )):
        if fields:
            a=json.loads(first.with_suffix(suffix).read_bytes())
            b=json.loads(second.with_suffix(suffix).read_bytes())
            if any(a[key]!=b[key] for key in fields):return False
    return True

def freeze_source(save,fresh=False):
    if fresh:
        from save_ready import completed_save
        with completed_save(save) as ready:
            source=_freeze_source(save,True)
            assert hash_file(source)==ready['sha256'],'Opening changed while pairing'
            return source
    return _freeze_source(save,False)


def _freeze_source(save,fresh=False):
    """Copy the selected prepaired opening into the immutable version store."""
    source=matching_save(save)
    if source!=save.resolve():return source
    sha=hash_file(source)
    if fresh:
        assert not any(source.with_suffix(suffix).exists() for suffix in SUFFIXES)
        verify_fresh_opening(source)
    else:
        load_ledger(source.with_suffix(SUFFIXES[0]),source)
        from service_fleet import decode
        decode(source.with_suffix(SUFFIXES[2]),source)
        for suffix,key in ((SUFFIXES[1],'save_sha256'),(SUFFIXES[3],'output_sha')):
            assert json.loads(source.with_suffix(suffix).read_bytes())[key]==sha
    archive=archive_path(source,sha)
    archive.parent.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='opening-',dir=archive.parent.parent) as temp:
        staging=Path(temp)/'staging';staging.mkdir()
        destination=staging/archive.name
        destination.write_bytes(source.read_bytes())
        assert hash_file(destination)==sha
        if fresh:
            save_ledger(destination.with_suffix(SUFFIXES[0]),destination,bytes(SIZE))
            dump(destination.with_suffix(SUFFIXES[1]),dict(save_sha256=sha,rows_hex=bytes(1024).hex()))
            encode(destination.with_suffix(SUFFIXES[2]),destination,bytes(LENGTHS[2]))
            dump(destination.with_suffix(SUFFIXES[3]),dict(output_sha=sha,depots=[]))
        else:
            for suffix in SUFFIXES[:-1]:
                destination.with_suffix(suffix).write_bytes(source.with_suffix(suffix).read_bytes())
        dump(destination.with_suffix(SUFFIXES[-1]),dict(schema=2,save_sha256=sha,prepaired=True))
        assert hash_file(source)==sha
        staging.rename(archive.parent)
    return archive

def verify_fresh_opening(source):
    title=source.parent.name
    scenario=SAVES.parent/'Scen'/(title+'.scn')
    original,f=loadstate(scenario)
    saved,g=loadstate(source)
    stock=bank((saved,g),15)
    assert (int(stock[19,1479]),int(stock[13,3902]))==(0,0)
    assert [int(stock[n,3902]) for n in (12,15)]==[3943,10000]
    assert [int(stock[n,1479]) for n in (18,21)]==[15000,5000]
    label=title.encode('ascii').ljust(40,b'\0')
    assert saved.count(label)==1
    header=saved.index(label)+40
    assert struct.unpack_from('<HH',saved,header)==(2,0)
    for uid in range(16384):
        before=f[10]+744*uid;after=g[10]+744*uid
        assert original[before+738:before+743]==saved[after+738:after+743],uid

def pair(snapshot,source,expected_sha=None,versioned=False):
    snapshot,source=Path(snapshot),Path(source);raw=snapshot.read_bytes();assert len(raw)==STRIDE
    success,length,copied,_=struct.unpack_from('<4I',raw)
    assert success==1 and length==copied and length<255
    save=Path(raw[16:16+length*2].decode('utf-16-le'))
    save=save.resolve()
    parent=source.resolve().parent
    assert save.is_relative_to(SAVES.resolve())
    assert save.parent==parent or parent.parent==(OUT/'checkpoints'/save.parent.name).resolve()
    assert versioned or save!=source.resolve()
    sha=hash_file(save)
    if expected_sha is not None:assert sha==expected_sha,'Native save changed after the snapshot was collected'
    parent_sha=hash_file(source)
    if not versioned:assert not any(save.with_suffix(s).exists() for s in SUFFIXES)
    p=META;blocks=[]
    for n in LENGTHS:blocks.append(raw[p:p+n]);p+=n
    ch=struct.unpack_from('<12I',blocks[1]);sh=struct.unpack_from('<8I',blocks[2]);assert ch[0]==ch[6]==sh[0]==0
    before=load_ledger(source.with_suffix('.city-trucks.json'),source) if source.with_suffix('.city-trucks.json').exists() else bytes(SIZE)
    assert all(field(before,c*384+360)==field(blocks[0],c*384+360) for c in range(8192)),'New damage awaits workshop admission; refuse incomplete checkpoint'
    old=source.with_suffix('.repair-claims.json');claims=json.loads(old.read_bytes()) if old.exists() else dict(output_sha=hash_file(source),depots=[])
    assert claims['output_sha']==parent_sha
    d,f=loadstate(save);stock=bank((d,f),15)
    assert int(stock[13,3902])==0 and int(stock[19,1479])==sum(x['pending'] for x in claims['depots'])
    for c in range(8192):
        v=struct.unpack_from('<6i',blocks[2],32+c*24);q=f[9]+4+c*384
        assert min(v)>=0 and sum(v[:2])<=field(d,q+304) and sum(v[2:4])<=field(d,q+308),(c,v)
        if any(v[:4]):assert word(d,q+40)==2
    assert hash_file(save)==sha and hash_file(source)==parent_sha
    reserve=dict(save_sha256=sha,active=0,errors=0,entries=ch[7],issued=list(ch[8:10]),returned=list(ch[10:12]),rows_hex=blocks[1][48:1072].hex(),diagnostics=list(struct.unpack_from('<16I',blocks[1],1072)),nested_same_source=struct.unpack_from('<I',blocks[1],1136)[0])
    claims['parent_output_sha']=claims['output_sha'];claims['output_sha']=sha
    result=dict(schema=2 if versioned else 1,save_sha256=sha,parent_sha256=parent_sha,
        capture_sha256=hash_file(snapshot),native_completion_snapshot=True)
    def publish(destination):
        save_ledger(destination.with_suffix(SUFFIXES[0]),destination,blocks[0],parent_sha)
        dump(destination.with_suffix(SUFFIXES[1]),reserve)
        encode(destination.with_suffix(SUFFIXES[2]),destination,blocks[2])
        dump(destination.with_suffix(SUFFIXES[3]),claims)
        assert hash_file(save)==sha
        dump(destination.with_suffix(SUFFIXES[4]),result)
    if versioned:
        archive=archive_path(save,sha)
        result['archive']=str(archive)
        archive.parent.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(prefix='checkpoint-',dir=archive.parent.parent) as temp:
            staging=Path(temp)/'staging';staging.mkdir()
            destination=staging/archive.name
            destination.write_bytes(save.read_bytes())
            assert hash_file(destination)==sha
            publish(destination)
            try:staging.rename(archive.parent)
            except FileExistsError:
                assert hash_file(archive)==sha
                if not same_books(archive,destination):
                    (archive.parent/'ambiguous').touch(exist_ok=True)
                    raise ValueError('Conflicting book versions for identical native save')
    else:
        publish(save)
    print(json.dumps(result))
    return result

if __name__=='__main__':pair(*sys.argv[1:])
