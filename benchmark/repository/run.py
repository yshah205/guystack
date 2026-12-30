import json, pathlib, subprocess as sp, tempfile, shutil, time, sys
root=pathlib.Path.cwd()
task=json.loads(pathlib.Path(sys.argv[1]).read_text())
assert task["instance_id"] == "psf__requests-2317"
dest=pathlib.Path(sys.argv[2]).resolve()
dest.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as directory:
    work=pathlib.Path(directory)
    archive=work/'repo.tar.gz'
    sp.run(['curl','-fsSL','https://codeload.github.com/psf/requests/tar.gz/'+task['base_commit'],'-o',archive],check=True)
    clean=work/'clean'
    clean.mkdir()
    sp.run(['tar','-xzf',archive,'--strip-components','1','-C',clean],check=True)
    code="""import requests
s=requests.Session()
s.send=lambda request, **kwargs: request
assert s.request('GET','http://localhost').method=='GET'
assert s.request('POST','http://localhost',data='payload').headers['Content-Length']=='7'
assert s.request(b'GET','http://localhost').method=='GET'
"""
    def check(path):
        return sp.run(['/usr/bin/python3','-B','-c',code],cwd=path,capture_output=True,text=True,timeout=10)
    baseline=check(clean)
    assert baseline.returncode and 'AssertionError' in baseline.stderr,baseline.stderr
    cmd=['claude','-p','--model','sonnet','--setting-sources','project','--tools','Read,Edit,Grep,Glob','--allowedTools','Read,Edit,Grep,Glob','--strict-mcp-config','--no-session-persistence','--disable-slash-commands','--output-format','json','--max-turns','12']
    rules=(pathlib.Path.home()/'.claude/CLAUDE.md').read_text().split('<!-- guystack')[0]
    rows={}
    for arm,policy in [('base',''),('compact',(root/'benchmark/paired/compact/POLICY.md').read_text()),('full',(root/'POLICY.md').read_text())]:
        path=work/arm
        shutil.copytree(clean,path)
        start=time.monotonic()
        proc=sp.run(cmd+['--',rules+policy+'\nEdit only files in this disposable checkout to fix this issue. Preserve compatibility. End with a brief summary.\n'+task['problem_statement']],cwd=path,capture_output=True,text=True,stdin=sp.DEVNULL,timeout=120)
        if not proc.stdout.strip():
            rows[arm]={'exit':proc.returncode}
        else:
            data=json.loads(proc.stdout)
            changes=[str(f.relative_to(path)) for f in path.rglob('*.py') if not (clean/f.relative_to(path)).exists() or f.read_bytes()!=(clean/f.relative_to(path)).read_bytes()]
            result=check(path) if changes==['requests/sessions.py'] else None
            rows[arm]=dict(exit=proc.returncode,passed=result is not None and result.returncode==0,changed=changes,usage=data.get('usage'),seconds=round(time.monotonic()-start,2))
        print(arm,rows[arm],flush=True)
        (dest/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
