import hashlib, struct
from pathlib import Path
import numpy as np
from container_format import pack, unpack
LAB = Path('D:/WiTE2-Lab')
from game_target import SAVES
WEST = frozenset((8, 9, 10, 11, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 28, 29, 32, 38))

def loadstate(path):
 d=unpack(path);p=1056;fs={}
 for _ in range(36):
  addr,key,length,stride,_=struct.unpack_from('<5I',d,p)
  fs[key]=p+20;p+=20+length
 return d,fs

def bank(state,idx):
 d,fs=state;n=4096 if idx%2==1 else 1024
 return np.frombuffer(d,'<i4',40*n,fs[idx]).reshape(40,n)

def name(d,p):
 return d[p:p+40].split(bytes(1))[0].decode('cp1252',errors='replace')

def word(data, p):
    return struct.unpack_from('<H', data, p)[0]

def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def new_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        if path.read_bytes() != data:
            raise FileExistsError(path)
    else:
        with path.open('xb') as output:
            output.write(data)
