"""Wait for a complete native save and keep writers excluded while pairing it."""
from contextlib import contextmanager
import ctypes as C
from ctypes import wintypes as W
import gzip,hashlib,struct,time,zlib
from pathlib import Path
from container_format import unpack_bytes

class SaveNotReady(RuntimeError):pass

def layout(data):
    """A gzip header alone does not certify the game's complete 36-frame body."""
    position=1056;keys=set()
    for _ in range(36):
        _,key,length,_,_=struct.unpack_from('<5I',data,position)
        if key in keys:raise ValueError('Duplicate native frame')
        keys.add(key);position+=20+length
        if position>len(data):raise ValueError('Truncated native frame')
    if len(keys)!=36:raise ValueError('Incomplete native save')
    return len(keys)

def api():
    k=C.WinDLL('kernel32',use_last_error=True)
    specs={
        'CreateFileW':([W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE],W.HANDLE),
        'GetFileSizeEx':([W.HANDLE,C.POINTER(C.c_longlong)],W.BOOL),
        'ReadFile':([W.HANDLE,C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.c_void_p],W.BOOL),
        'CloseHandle':([W.HANDLE],W.BOOL),
    }
    for name,(args,result) in specs.items():
        getattr(k,name).argtypes=args;getattr(k,name).restype=result
    return k

def fingerprint(path):
    s=path.stat();return s.st_ino,s.st_size,s.st_mtime_ns

def try_reader(k,path):
    # FILE_SHARE_READ allows the parser to reopen the file, but excludes both
    # existing/new writers and replacement/deletion until pairing is finished.
    h=k.CreateFileW(str(path),0x80000000,1,None,3,0x08000000,None)
    if h==C.c_void_p(-1).value:
        error=C.get_last_error()
        if error in (2,3,32,33):return None
        raise C.WinError(error)
    return h

def contents(k,h):
    size=C.c_longlong()
    if not k.GetFileSizeEx(h,C.byref(size)):raise C.WinError(C.get_last_error())
    if not size.value:raise SaveNotReady('File is still empty')
    parts=[];remaining=size.value
    while remaining:
        capacity=min(remaining,1024*1024);buffer=C.create_string_buffer(capacity);count=W.DWORD()
        if not k.ReadFile(h,buffer,capacity,C.byref(count),None):raise C.WinError(C.get_last_error())
        if not count.value:raise SaveNotReady('Native file is incomplete')
        parts.append(buffer.raw[:count.value]);remaining-=count.value
    return b''.join(parts)

@contextmanager
def completed_save(path,timeout=300,stable_for=.75,poll=.2,notify=print):
    """Yield validated metadata with a read lock held for the entire pairing.

    Neither a paused writer nor a valid prefix can pass. A missing/partial save
    is retried; a persistent invalid file produces a bounded, useful error.
    """
    path=Path(path).resolve();k=api();deadline=time.monotonic()+timeout
    previous=None;unchanged_since=None;last_notice=time.monotonic();reason='File has not appeared';reader=None
    if notify:notify('Waiting for the game to finish saving '+path.name+' ...',flush=True)
    while time.monotonic()<deadline:
        h=None
        try:
            now=time.monotonic()
            try:current=fingerprint(path)
            except FileNotFoundError:current=None
            if current is None:
                previous=None;unchanged_since=None
            elif current!=previous:
                previous=current;unchanged_since=now
            elif now-unchanged_since>=stable_for:
                h=try_reader(k,path)
                if h is None:reason='The game still has the file open for writing'
                else:
                    encoded=contents(k,h)
                    if fingerprint(path)!=current:
                        raise SaveNotReady('File changed before the read lock was acquired')
                    try:frames=layout(unpack_bytes(encoded))
                    except (AssertionError,EOFError,gzip.BadGzipFile,zlib.error,struct.error,ValueError) as e:
                        raise SaveNotReady('Container is not complete: '+str(e)) from e
                    receipt=dict(path=str(path),bytes=len(encoded),sha256=hashlib.sha256(encoded).hexdigest(),frames=frames,writer_closed=True)
                    # Keep this handle alive while freeze_source reads/copies
                    # the source. Do not catch exceptions from the caller.
                    if notify:notify('Save complete: '+path.name+' ('+str(len(encoded))+' bytes). Verifying opening and live fields ...',flush=True)
                    reader=h;h=None
                    break
        except SaveNotReady as e:reason=str(e)
        finally:
            if h is not None:k.CloseHandle(h)
        now=time.monotonic()
        if notify and now-last_notice>=5:
            notify('Still waiting for '+path.name+': '+reason,flush=True);last_notice=now
        time.sleep(min(poll,max(0,deadline-time.monotonic())))
    else:
        raise TimeoutError('Save did not become complete: '+path.name+'. '+reason+'. Keep the opening idle and save again; do not end the turn.')
    try:yield receipt
    finally:k.CloseHandle(reader)
