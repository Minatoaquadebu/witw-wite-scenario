"""Scenario-scoped controller with save-matched external truck accounts."""
from donor_runtime import *
from shadow_city_accounts import allocate,redirect,save_ledger,load_ledger,SIZE
from unit_ready_returns import build as returns
from owned_factory import build as factories
from owned_lendlease import build as lendlease
from base_national_hq import build as hqs
from pathlib import Path
import json,subprocess
from attempt_records import Attempt,IdleStop,StartupConflict

def run(pid,suffix,turn,reserve_enabled=False,case='AP',source_name=None,service_enabled=False,priority_enabled=False,checkpoint_enabled=False,versioned=False,fresh=False,replay=None,bombing_enabled=False):
    assert case=='43F'
    from campaign_config import campaign_title
    title=campaign_title(case,suffix);folder=SAVES/title
    target=folder/f'Save turn {week(turn)} So.sav'
    source=folder/'a.sav' if turn==2 else folder/f'Save turn {week(turn-1)} So.sav'
    if turn>2 and (folder/f'Settled AP {turn-1:03d}.sav').exists():source=folder/f'Settled AP {turn-1:03d}.sav'
    if source_name is not None:
        assert Path(source_name).name==source_name
        source=folder/source_name
    assert source.exists()
    if replay:
        assert versioned and len(replay)==8 and all(c in '0123456789abcdef' for c in replay)
        evidence=OUT/'replays'/f'{case}{suffix}-{replay}'
        evidence.mkdir(parents=True,exist_ok=True)
        if target.exists():
            from native_trials import new_file
            previous=evidence/f'before-{turn:03d}'
            previous.mkdir()
            archived=previous/target.name
            digest=hash_file(target)
            new_file(archived,target.read_bytes())
            assert hash_file(archived)==hash_file(target)==digest
            for extension in ('.city-trucks.json','.reserve-trucks.json','.service-trucks.json'):
                sidecar=target.with_suffix(extension)
                if sidecar.exists():new_file(archived.with_suffix(extension),sidecar.read_bytes())
            for log in (folder/'logs').glob(f'*(Turn {week(turn)} *).txt'):
                new_file(previous/log.name,log.read_bytes())
            dump(previous/'index.json',dict(visible=str(target),sha256=digest))
    else:
        if target.exists():
            raise StartupConflict('This turn already has a native result. Choose RESUME with a paired checkpoint, or --replay to preserve and replay it. Existing saves were not changed.')
        evidence=OUT
    visible_source=source.resolve()
    if versioned:
        assert checkpoint_enabled
        from pair_captured_checkpoint import freeze_source
        assert not fresh or turn==2
        source=freeze_source(visible_source,fresh)
    stop_file=evidence/f'{case}{suffix}-{turn:03d}.stop' if replay else None
    if replay:assert not stop_file.exists(),'Stale explicit stop request'
    prior_city=source.with_suffix('.city-trucks.json')
    initial=None if turn==2 and not prior_city.exists() else load_ledger(prior_city,source)
    k=kernel_api();m=module(k,pid);h=k.OpenProcess(0x438,False,pid);assert h
    g=SideGuards(k,h,pid,m['base'])
    from scenario_scope import Binding,ScopeChanged,status
    binding=None
    attempt=None
    assert title in subprocess.check_output(['powershell','-NoProfile','-Command',f'(Get-Process -Id {pid}).MainWindowTitle'],encoding='utf8',errors='replace')
    def select(a,old,new):
        assert read(k,h,a,len(old))==old
        protection=W.DWORD();assert k.VirtualProtectEx(h,a,len(new),0x40,C.byref(protection))
        try:
            n=C.c_size_t();buf=C.create_string_buffer(new)
            assert k.WriteProcessMemory(h,a,buf,len(new),C.byref(n)) and n.value==len(new)
            assert k.FlushInstructionCache(h,a,len(new))
        finally:
            prev=W.DWORD();assert k.VirtualProtectEx(h,a,len(new),protection.value,C.byref(prev))
    from damage_by_nation import main as damage
    try:
        from verify_shadow_source import verify
        checkpoint=verify(k,h,m['base'],source)
        binding=Binding(pid,k,h,m['base'])
        if not replay:
            attempt=Attempt(OUT,case,suffix,turn,pid,source,hash_file(source))
            evidence=attempt.directory
            stop_file=evidence/f'{case}{suffix}-{turn:03d}.stop'
            print('Run records:',evidence,flush=True)
        shadow=allocate(g,initial);chosen,relocations=redirect(rules(m['base']),m['base'],shadow)
        selected=g.build(chosen)
        from shadow_depot_guard import wrap
        selected,depot_guard=wrap(g,selected)
        reserve_state=None;selector=None
        if reserve_enabled:
            from reserve_fleet import build as reserve_build,STATE_SIZE
            prior=source.with_suffix('.reserve-trucks.json');opening=None
            if prior.exists():
                receipt=json.loads(prior.read_bytes());assert receipt['save_sha256']==hash_file(source)
                opening=bytes(48)+bytes.fromhex(receipt['rows_hex'])+bytes(68)
            extra,reserve_state,selector,_=reserve_build(g,opening);selected.extend(extra)
        service_state=None;service_selector=None
        if service_enabled:
            from service_fleet import build as service_build,decode,encode,STATE_SIZE as SERVICE_SIZE
            prior=source.with_suffix('.service-trucks.json')
            opening=decode(prior,source) if prior.exists() else None
            selected,service_state,service_selector=service_build(g,selected,opening)
        priority_state=None
        if priority_enabled:
            assert service_state
            from service_priority import build as priority_build
            extra,priority_state=priority_build(g,service_state);selected.extend(extra)
        save_state=None
        if checkpoint_enabled:
            assert reserve_state and service_state
            from save_ledger_snapshot import build as save_build,completed
            from pair_captured_checkpoint import pair as pair_save
            from native_trials import new_file
            save_capacity=8
            save_rules,save_state=save_build(g,(shadow,reserve_state,service_state),save_capacity,rolling=versioned)
            selected.extend(save_rules)
            capture_dir=evidence/f'{case}{suffix}-{turn:03d}-save-events'
        r,counter,_,_=returns(g,selector,service_selector);selected.append(r)
        production,_,_=factories(g);selected.extend(production)
        selected.append(lendlease(g));selected.extend(hqs(g))
        if bombing_enabled:
            from depot_bombing_types import build as bombing_types
            selected.append(bombing_types(g))
        from damage_by_nation import LOSS_SELECTOR,PATCH_OFFSET,FUNCTION_RVA
        damage_old=LOSS_SELECTOR;damage_new=bytearray(damage_old);damage_new[PATCH_OFFSET]=0xeb
        selected.append((m['base']+FUNCTION_RVA,damage_old,bytes(damage_new)))
        selected=binding.wrap(g,selected)
        filenames=('scenario_scope.py','campaign_config.py','game_target.py','shadow_runtime.py','shadow_city_accounts.py','shadow_depot_guard.py','shadow_repair_settlement.py','donor_runtime.py','base_national_hq.py','owned_factory.py','owned_lendlease.py','unit_ready_returns.py','reserve_fleet.py','reserve_fleet_core.c','reserve_fleet_core.obj')
        if service_enabled:filenames+=('service_fleet.py','service_fleet_core.c','service_fleet_core.obj','service_repair_settlement.py')
        filenames+=('verify_shadow_source.py','attempt_records.py',)
        if priority_enabled:filenames+=('service_priority.py','service_priority_core.c','service_priority_core.obj')
        if checkpoint_enabled:filenames+=('save_ledger_snapshot.py','save_completion_probe.py','pair_captured_checkpoint.py')
        if bombing_enabled:filenames+=('depot_bombing_types.py',)
        hashes={n:hash_file(Path(__file__).parent/n) for n in filenames}
        dump(evidence/f'{case}{suffix}-{turn:03d}-pid{pid}-installed-rules.json',dict(module=m,shadow=shadow,scope_state=binding.state,scope_epoch=binding.epoch,reserve_state=reserve_state,service_state=service_state,priority_state=priority_state,rules=[dict(address=a,old=o.hex(),new=n.hex()) for a,o,n in selected],blocks=[dict(address=a,hex=read(k,h,a,4096).hex()) for a in g.blocks if a!=shadow],source_hashes=hashes))
        saves=[];end_snapshot=None;paired_saves=[]
        if save_state:capture_dir.mkdir(exist_ok=False)
        with ExitStack() as restore:
            binding.check()
            for a,o,n in selected:select(a,o,n);restore.callback(select,a,n,o)
            if attempt:attempt.update('active',matched_fields=checkpoint['matched_fields'],installed_entries=len(selected))
            print('AP external city ledger ACTIVE; source',source,'target',target,flush=True)
            # Player planning has no fixed time limit. An explicit stop file
            # still restores hooks at an idle screen, including between turns.
            while not (end_snapshot is not None if save_state else target.exists()):
                try:binding.check()
                except ScopeChanged:
                    while status(k,h,binding.record)['loading']:time.sleep(.1)
                    time.sleep(1)
                    raise
                if stop_file.exists():raise IdleStop('Explicit idle-screen stop request; restoring hooks')
                if save_state:
                    events=list(completed(k,h,save_state,save_capacity,len(saves),rolling=versioned))
                    for position,(index,path,data) in enumerate(events):
                        saves.append((index,path,None))
                        capture=capture_dir/f'{index:02d}.bin';new_file(capture,data)
                        if path is None or path.resolve().parent!=folder.resolve() or path.suffix.lower()!='.sav':
                            continue
                        if path.resolve()==target.resolve():
                            assert end_snapshot is None
                            end_snapshot=data
                        elif versioned or path.resolve()!=visible_source:
                            try:
                                assert not any(later is not None and later.resolve()==path.resolve()
                                    for _,later,_ in events[position+1:]),'This filename was saved again before its prior version could be read'
                                observed_sha=hash_file(path)
                                record=pair_save(capture,source,observed_sha,versioned=versioned)
                                paired_saves.append(dict(path=str(path),paired=True,sha256=record['save_sha256'],archive=record.get('archive')))
                            except (AssertionError,OSError,ValueError,KeyError) as failure:
                                paired_saves.append(dict(path=str(path),paired=False,reason=str(failure)))
                time.sleep(.4)
        for i in range(60):
            try:loadstate(target);break
            except Exception:
                if i==59:raise
                time.sleep(.5)
        visible_target=target
        if replay:
            archived=evidence/target.name
            digest=hash_file(target)
            new_file(archived,target.read_bytes())
            assert hash_file(archived)==hash_file(target)==digest
            target=archived
        ledger=read(k,h,shadow,SIZE)
        if save_state:
            from save_ledger_snapshot import META,SERVICE_SIZE as SNAPSHOT_SERVICE_SIZE
            assert end_snapshot[META:META+SIZE]==ledger
            assert end_snapshot[META+SIZE:META+SIZE+STATE_SIZE]==read(k,h,reserve_state,STATE_SIZE)
            assert end_snapshot[-SNAPSHOT_SERVICE_SIZE:]==read(k,h,service_state,SNAPSHOT_SERVICE_SIZE)
            dump(capture_dir/'index.json',dict(count=len(saves),final_save_sha256=hash_file(target),final_books_equal=True,
                paths=[str(path) if path is not None else None for _,path,_ in saves],paired_saves=paired_saves))
        sidecar=target.with_suffix('.city-trucks.json');save_ledger(sidecar,target,ledger,hash_file(source))
        assert load_ledger(sidecar,target)==ledger
        reserve_record=None
        if reserve_state:
            rb=read(k,h,reserve_state,STATE_SIZE);active,context,row,ea,eu,ret,errors,entries,si,wi,sr,wr=struct.unpack_from('<12I',rb)
            reserve_record=dict(save_sha256=hash_file(target),active=active,errors=errors,entries=entries,issued=[si,wi],returned=[sr,wr],rows_hex=rb[48:1072].hex(),diagnostics=list(struct.unpack_from('<16I',rb,1072)),legacy_unassigned_fleets='Remain native/common; no invented source allocation')
            reserve_record['nested_same_source']=struct.unpack_from('<I',rb,1136)[0]
            dump(target.with_suffix('.reserve-trucks.json'),reserve_record)
        service_record=encode(target.with_suffix('.service-trucks.json'),target,read(k,h,service_state,SERVICE_SIZE)) if service_state else None
        priority_record=None
        if priority_state:
            ph=struct.unpack('<9I',read(k,h,priority_state,36))
            priority_record=dict(active=ph[0],owner=ph[1],unit=ph[2],errors=ph[3],entries=ph[4],issued=list(ph[5:7]),shared=list(ph[7:9]))
            from service_priority import MANUAL_OFFSET
            mh=struct.unpack('<5I',read(k,h,priority_state+MANUAL_OFFSET,20))
            priority_record['manual_motorization']=dict(entries=mh[0],issued=list(mh[1:3]),shared=list(mh[3:5]))
        result=dict(source=str(source),visible_source=str(visible_source),source_sha=hash_file(source),save=str(target),visible_save=str(visible_target),sha256=hash_file(target),returned=list(struct.unpack('<2i',read(k,h,counter,8))),ledger=str(sidecar),ledger_sha=hash_file(sidecar),relocations=relocations,source_hashes=hashes,reserve=reserve_record,service=service_record,priority=priority_record,depot_guard=list(struct.unpack('<4I',read(k,h,depot_guard,16))),original_restored=all(read(k,h,a,len(o))==o for a,o,n in selected))
        runtime_file=evidence/f'{case}{suffix}-{turn:03d}-runtime.json'
        dump(runtime_file,result)
        if reserve_record:assert reserve_record['active']==reserve_record['errors']==0,reserve_record
        if service_record:assert service_record['errors']==0,service_record
        if priority_record:assert priority_record['active']==priority_record['errors']==0,priority_record
        from shadow_repair_settlement import settle
        custom=None
        if service_enabled:
            from service_repair_settlement import prepare as custom
        output=folder/f'Settled AP {turn:03d} {replay}.sav' if replay else None
        settled=settle(g,source,target,turn,prepare_function=custom,output=output,scope=binding)
        if replay:
            dump(evidence/f'{case}{suffix}-{turn:03d}-settled.json',dict(save=str(settled),sha256=hash_file(settled)))
        print('AP saved native autosave and paired independent ledger; hooks restored.',flush=True)
        if attempt:attempt.update('completed',settled=str(settled),settled_sha256=hash_file(settled),runtime=str(runtime_file))
        return settled
    except BaseException as failure:
        if attempt:
            try:attempt.update('stopped' if isinstance(failure,IdleStop) else 'failed',error_type=type(failure).__name__,error=str(failure))
            except OSError as log_failure:print('Could not update attempt status:',log_failure,flush=True)
        raise
    finally:
        if binding:
            binding.close()
        # A loader boundary can leave an original-path trampoline on the native
        # stack. Its now-unreachable allocation lives until process exit.
        if not binding or not binding.changed:g.close()
        k.CloseHandle(h)

if __name__=='__main__':run(int(sys.argv[1]),' AS' if sys.argv[2]=='AS' else '',int(sys.argv[3]),'--reserve' in sys.argv)
