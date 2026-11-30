import csv,json,subprocess,argparse
from pathlib import Path
from game_target import GAME
from western_player_patch import kernel_api,module
def select_game():
    result=subprocess.run(['tasklist','/FI','IMAGENAME eq WarInTheEast2.exe','/FO','CSV','/NH'],
                          check=True,capture_output=True)
    rows=csv.reader(result.stdout.decode('mbcs',errors='replace').splitlines())
    kernel=kernel_api()
    games=[]
    for row in rows:
        if len(row)<2 or row[0].lower()!='warintheeast2.exe' or not row[1].isdigit():
            continue
        candidate=int(row[1])
        try:
            path=Path(module(kernel,candidate)['path']).resolve()
        except (OSError,RuntimeError):
            continue
        if path==GAME.resolve():
            games.append(candidate)
    if not games:
        raise SystemExit(f'Start {GAME} first.')
    if len(games)==1:
        return games[0]
    print('Matching game process IDs:',*games)
    choice=input('Enter the ID of your game (see Task Manager): ').strip()
    if not choice.isdigit() or int(choice) not in games:
        raise SystemExit('No matching game selected.')
    return int(choice)



def run(pid,action):
    from scenario_scope import command
    return command(pid,action)
