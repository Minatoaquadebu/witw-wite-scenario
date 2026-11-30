"""Prepare at the main menu, then attach only to a verified patch campaign."""
import argparse,json,struct,time
from datetime import date
from pathlib import Path
from assault_hq_plus_one import select_game
from campaign_config import TITLE
from game_target import SAVES
from native_trials import loadstate
from scenario_scope import command,ScopeChanged,open_scope,path_for,status
from resume_after_game_load import resume,continue_campaign
from attempt_records import opening_ready,IdleStop,StartupConflict
from save_ready import fingerprint

def wait_campaign(pid,title,source,baseline):
    k,h,_=open_scope(pid)
    try:
        record=json.loads(path_for(pid).read_bytes())
        while True:
            current=status(k,h,record)
            if not current['enabled']:raise ScopeChanged('Patch was disabled while waiting')
            if current['effective'] and current['title']==title and not current['loading']:
                if current['bound']:raise StartupConflict('A controller is already active for this game. Keep its console open.')
                if opening_ready(source,baseline,current['path']):return
            time.sleep(.2)
    finally:k.CloseHandle(h)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',nargs='?',choices=('prepare','new','resume','off'))
    p.add_argument('--pid',type=int)
    p.add_argument('--save',help='Checkpoint filename, in this patch campaign only')
    p.add_argument('--symbols',action='store_true')
    p.add_argument('--through',type=int,default=105)
    a=p.parse_args();pid=a.pid or select_game()
    if a.mode=='off':print(json.dumps(command(pid,'restore')));return
    print(json.dumps(command(pid,'apply')),flush=True)
    if a.mode=='prepare':return
    mode=a.mode
    if mode is None:
        print('Keep this console open. 1 = NEW patch campaign; 2 = RESUME a paired checkpoint',flush=True)
        mode={'1':'new','2':'resume'}.get(input('Choose 1 or 2: ').strip())
        if mode is None:raise ValueError('Choose 1 or 2')
    suffix=' AS' if a.symbols else '';folder=SAVES/(TITLE+suffix)
    if mode=='new':
        source=folder/'a.sav'
        try:baseline=fingerprint(source)
        except FileNotFoundError:baseline=None
        if baseline is not None:
            print('Existing a.sav found. To recover this untouched opening, LOAD a.sav in the game now. To start over, Pick Scenario and SAVE a again. Wait for ACTIVE before playing.',flush=True)
        else:
            print('In the game: Pick Scenario > '+TITLE+suffix+'. Save the untouched opening as a.sav; wait for ACTIVE before playing.',flush=True)
        wait_campaign(pid,TITLE+suffix,source,baseline)
        continue_campaign(pid,'43F',suffix,2,'a.sav',True,a.through,True)
    else:
        expected=a.save or input('At the main menu, enter the paired checkpoint filename (example: Settled AP 002.sav): ').strip()
        if Path(expected).name!=expected:raise ValueError('Enter only a filename')
        raw,f=loadstate(folder/expected)
        day,month,year=struct.unpack_from('<3H',raw,f[21]+0x3f6a2)
        side=struct.unpack_from('<H',raw,f[21]+868)[0]
        assert side in (1,2)
        turn=(date(year,month,day)-date(1943,7,3)).days//7+1+(side==2)
        print('Load '+expected+' in the game; wait for ACTIVE. Next Allied turn: '+str(turn),flush=True)
        resume(pid,'43F',a.symbols,turn,expected,86400,True,through=a.through)

if __name__=='__main__':
    try:main()
    except ScopeChanged as e:
        print(str(e)+' Controller stopped. Return to the main menu and restart Start.cmd to resume with matching books.',flush=True)
    except IdleStop:
        print('Controller stopped at the idle screen; runtime entries restored. Old run records were preserved.',flush=True)
    except (TimeoutError,StartupConflict) as e:
        print('START NOT COMPLETED: '+str(e),flush=True)
        raise SystemExit(1)
