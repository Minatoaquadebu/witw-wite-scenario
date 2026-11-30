import json, struct
from datetime import date, timedelta
from pathlib import Path
from native_trials import new_file
OUT = Path(__file__).resolve().parent / "results/london"

def week(turn):
    day=date(1943,7,3)+timedelta(weeks=turn-1)
    return f'{turn:03d} {day.month}-{day.day}-{day.year}'

def field(data, offset):
    return struct.unpack_from('<i', data, offset)[0]

def put(data, offset, value):
    if not 0 <= value <= 2147483647:
        raise ValueError('Invalid vehicle stock')
    struct.pack_into('<i',data,offset,value)

def dump(path, value):
    new_file(path,(json.dumps(value,indent=2)+'\n').encode())
