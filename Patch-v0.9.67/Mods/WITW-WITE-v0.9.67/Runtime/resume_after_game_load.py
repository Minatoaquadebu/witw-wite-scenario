"""Wait at D-lab main menu and attach one turn after a verified campaign load."""
import argparse
import json
from pathlib import Path
import subprocess
import time
import uuid

from campaign_load_probe import main as trace
from campaign_trucks import OUT
from damage_by_nation import kernel_api, module, read
from native_trials import SAVES, hash_file
from pair_captured_checkpoint import matching_save
from save_completion_probe import snapshot
from shadow_city_accounts import load_ledger
from service_fleet import decode
from shadow_runtime import run
from verify_shadow_source import verify


def continue_campaign(pid, case, suffix, turn, expected, versioned, through=None, fresh=False,replay=None):
    for next_turn in range(turn, (through or turn) + 1):
        settled=run(pid, suffix, next_turn, True, case=case, source_name=expected,
            service_enabled=True, priority_enabled=True, checkpoint_enabled=True,
            versioned=versioned, fresh=fresh and next_turn==turn,replay=replay,bombing_enabled=True)
        expected=settled.name


def resume(pid, case, symbols, turn, expected, timeout, versioned=False, verify_only=None, through=None,replay=None):
    suffix = ' AS' if symbols else ''
    from campaign_config import campaign_title
    title = campaign_title(case,suffix)
    folder = SAVES / title
    source = (folder / expected).resolve()
    if source.parent != folder.resolve() or source.suffix.lower() != '.sav':
        raise ValueError('Choose a save in the named D lab campaign')
    source_sha = hash_file(source)
    ledger_source=matching_save(source)
    load_ledger(ledger_source.with_suffix('.city-trucks.json'), ledger_source)
    decode(ledger_source.with_suffix('.service-trucks.json'), ledger_source)
    for extension, key in (('.reserve-trucks.json', 'save_sha256'), ('.repair-claims.json', 'output_sha')):
        if json.loads(ledger_source.with_suffix(extension).read_bytes())[key] != source_sha:
            raise ValueError(f'Ledger does not match {source.name}: {extension}')

    window_title = subprocess.check_output(['powershell', '-NoProfile', '-Command', f'(Get-Process -Id {pid}).MainWindowTitle'], text=True).strip()
    if '***' in window_title:
        raise RuntimeError('Start the watcher from the D lab main menu')
    evidence=OUT/'replays'/f'{case}{suffix}-{replay}' if replay else OUT
    evidence.mkdir(parents=True,exist_ok=True)
    manifest = verify_only or evidence / f'{case}{suffix}-{turn:03d}-resume-load.json'
    if manifest.exists():
        manifest=manifest.with_name(manifest.stem+'-'+uuid.uuid4().hex[:8]+manifest.suffix)
    trace(pid, 'install', manifest)
    api = kernel_api()
    handle = api.OpenProcess(0x410, False, pid)
    try:
        record = json.loads(manifest.read_bytes())
        process = module(api, pid)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if manifest.with_suffix('.stop').exists():
                return
            loads = snapshot(api, handle, record)['records']
            if loads:
                last = loads[-1]
                if last['success'] != 1 or last['length'] != last['copied'] or Path(last['name']).resolve() != source:
                    raise RuntimeError(f'Loaded a different or incomplete checkpoint: {last}')
                # The native caller restores its UI after this event. Recheck
                # player/title and immutable save before enabling any accounting.
                time.sleep(1)
                assert hash_file(source) == source_sha
                report=verify(api, handle, process['base'], source)
                report.update(save=str(source),books=str(ledger_source))
                print(json.dumps(report), flush=True)
                break
            time.sleep(0.4)
        else:
            raise TimeoutError('The selected checkpoint was not loaded')
    finally:
        if handle:
            api.CloseHandle(handle)
        trace(pid, 'restore', manifest)

    if verify_only:
        from campaign_trucks import dump
        dump(verify_only.with_suffix('.verified.json'),report)
    else:
        continue_campaign(pid,case,suffix,turn,source.name,versioned,through,replay=replay)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('pid', type=int)
    parser.add_argument('case', choices=('43F',))
    parser.add_argument('turn', type=int)
    parser.add_argument('expected')
    parser.add_argument('--symbols', action='store_true')
    parser.add_argument('--timeout', type=int, default=300)
    parser.add_argument('--versioned', action='store_true')
    parser.add_argument('--verify-only', type=Path)
    parser.add_argument('--through',type=int,help='Rearm each subsequent turn without returning to the main menu')
    parser.add_argument('--new',action='store_true',help='Attach after saving the opening screen of a new D lab campaign')
    parser.add_argument('--replay',action='store_true',help='Rewind a recorded campaign while preserving prior logistics saves')
    args = parser.parse_args()
    if args.through is not None and (not args.versioned or args.verify_only or not 2<=args.turn<=args.through<=105):
        parser.error('--through requires versioned play and a valid ending turn')
    if args.replay and (not args.versioned or args.verify_only or args.new):
        parser.error('--replay requires versioned play from a prior save')
    if args.new:
        if args.turn!=2 or not args.versioned or args.verify_only:
            parser.error('--new requires turn 2 and versioned play')
        continue_campaign(args.pid,args.case,' AS' if args.symbols else '',args.turn,args.expected,True,args.through,True)
    else:
        replay=uuid.uuid4().hex[:8] if args.replay else None
        resume(args.pid, args.case, args.symbols, args.turn, args.expected, args.timeout,args.versioned,args.verify_only,args.through,replay)
