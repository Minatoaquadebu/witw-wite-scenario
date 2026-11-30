"""Windows regression: native-style slow writers, bad data and pairing locks."""
import json,struct,sys,tempfile,threading,time
from pathlib import Path
R=Path(__file__).resolve().parents[1]/'Mods/WITW-WITE-v0.9.67/Runtime'
sys.path.insert(0,str(R));sys.path.insert(1,str(R/'deps'))
from container_format import pack,unpack,unpack_bytes
from save_ready import completed_save,layout,api,try_reader

def payload(tag=b'a'):
    return bytes(1056)+b''.join(struct.pack('<5I',0,i,len(tag),1,0)+tag for i in range(36))

def tests():
    passed=[]
    with tempfile.TemporaryDirectory(prefix='wite-save-ready-') as folder:
        folder=Path(folder);path=folder/'a.sav';raw=payload();encoded=pack(raw)
        assert unpack_bytes(encoded)==raw
        path.write_bytes(encoded);assert unpack(path)==raw;passed.append('Parser byte/path parity')
        with completed_save(path,timeout=2,stable_for=.02,poll=.01,notify=None) as record:
            assert record['frames']==36 and record['bytes']==len(encoded)
            try:
                with path.open('wb'):pass
            except PermissionError:pass
            else:raise AssertionError('A paired source must refuse overwrite')
        path.write_bytes(encoded);passed.append('Complete save and lock spans pairing; unlock afterwards')

        opened=threading.Event();closed=threading.Event();errors=[]
        def slow_writer():
            try:
                with path.open('wb') as file:
                    opened.set();time.sleep(.15)
                    file.write(encoded[:2]);file.flush();time.sleep(.15)
                    file.write(encoded[2:-8]);file.flush();time.sleep(.25)
                    file.write(encoded[-8:]);file.flush();time.sleep(.15)
                closed.set()
            except BaseException as e:errors.append(e);opened.set();closed.set()
        thread=threading.Thread(target=slow_writer);thread.start();assert opened.wait(2)
        with completed_save(path,timeout=3,stable_for=.02,poll=.01,notify=None) as record:
            assert closed.is_set() and not errors and record['frames']==36
        thread.join();passed.append('Empty file, 2-byte prefix, missing footer and paused open writer never attach')

        for label,data in (('Unsupported closed file',b'wrong-format'),('Truncated gzip',encoded[:-6]),('Bad gzip CRC',encoded[:-8]+bytes(8)),('Incomplete native frames',pack(bytes(1056)))):
            path.write_bytes(data)
            try:
                with completed_save(path,timeout=.12,stable_for=.01,poll=.01,notify=None):
                    raise AssertionError(label+' was accepted')
            except TimeoutError as e:assert 'Save did not become complete' in str(e)
            # Ensure unsuccessful probes never leave a writer-blocking handle.
            path.write_bytes(encoded);passed.append(label+' refused and read handle released')

        try:
            with completed_save(path,timeout=2,stable_for=.01,poll=.01,notify=None):
                raise LookupError('pairing validation failed')
        except LookupError:pass
        else:raise AssertionError('Caller exception swallowed')
        path.write_bytes(encoded);passed.append('Pairing exception propagates once, source lock released')

        missing=folder/'not-yet.sav'
        def create_later():time.sleep(.08);missing.write_bytes(encoded)
        thread=threading.Thread(target=create_later);thread.start()
        with completed_save(missing,timeout=2,stable_for=.01,poll=.01,notify=None) as record:assert record['frames']==36
        thread.join();passed.append('Wait before initial native file creation')
    return dict(accepted=True,cases=len(passed),checks=passed)

if __name__=='__main__':print(json.dumps(tests(),indent=2))
