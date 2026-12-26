import urllib.request,webbrowser,sys,subprocess,pathlib
url='http://127.0.0.1:8765/'
try:
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url,timeout=2) as r:
        if b'CaseUp' not in r.read():raise SystemExit('Port 8765 is already used by another service')
    webbrowser.open(url)
except OSError:
    sys.exit(subprocess.call([sys.executable,str(pathlib.Path(__file__).with_name('app.py')),'--open']))
