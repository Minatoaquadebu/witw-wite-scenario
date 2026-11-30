"""Locate the selected, version-pinned game without editing its executable."""
import hashlib,os
from pathlib import Path

SHA='b1a81ff9e195c15518d867dcec48c8c07b319af294966640b174b9569e00ba61'
HERE=Path(__file__).resolve().parent
def discover():
    if os.environ.get('WITW_GAME_DIR'):return Path(os.environ['WITW_GAME_DIR']).resolve()
    for parent in HERE.parents:
        if (parent/'WarInTheEast2.exe').is_file():return parent
    return Path('D:/WiTE2-Lab/Game')
ROOT=discover();GAME=ROOT/'WarInTheEast2.exe'
DATA=Path('D:/WiTE2-Lab/ReserveTest55/Dat') if ROOT==Path('D:/WiTE2-Lab/Game') else ROOT/'Dat'
SAVES=DATA/'Save'
def validate(path):
    if not __debug__:raise RuntimeError('Run Python without optimization; verification assertions are required.')
    path=Path(path).resolve()
    if path!=GAME.resolve() or hashlib.sha256(path.read_bytes()).hexdigest()!=SHA:
        raise RuntimeError('Choose the selected WiTE2 1.05.02 game instance.')

