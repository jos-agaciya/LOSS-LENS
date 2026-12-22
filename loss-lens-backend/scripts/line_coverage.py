"""Lightweight Python 3.11 executable-line tracing for the app, including worker threads."""
import os,sys,trace,threading
from pathlib import Path
import pytest

def coverage():
    files={os.path.normcase(str(p.resolve())):p for p in Path("app").rglob("*.py")}
    lines={key:set(trace._find_executable_linenos(str(p)))-{0} for key,p in files.items()}
    hits={key:set() for key in files}
    cache={}
    def calls(frame,event,arg):
        name=frame.f_code.co_filename
        if name not in cache: cache[name]=hits.get(os.path.normcase(name))
        target=cache[name]
        if target is None: return None
        def record(frame,event,arg):
            if event=="line": target.add(frame.f_lineno)
            return record
        return record
    threading.settrace(calls)
    sys.settrace(calls)
    try:
        result=pytest.main(["-q","--tb=short"])
    finally:
        sys.settrace(None)
        threading.settrace(None)
    covered=sum(len(lines[k]&hits[k]) for k in files)
    total=sum(map(len,lines.values()))
    print(f"app executable lines {covered}/{total} ({100*covered/total:.1f}%)")
    return result

if __name__=="__main__": sys.exit(coverage())
