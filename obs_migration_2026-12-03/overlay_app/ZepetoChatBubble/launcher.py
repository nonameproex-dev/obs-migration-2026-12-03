import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request
import tkinter as tk
from tkinter import messagebox

folder=Path(__file__).resolve().parent
runtime=folder.parents[1]/'work'/'zepeto'
def ready(url):
    try:
        with urllib.request.urlopen(url,timeout=2) as r: return r.status==200
    except Exception: return False

try:
    if ready('http://127.0.0.1:18766/state'):
        import ctypes
        hwnd=ctypes.windll.user32.FindWindowW(None,'NONAME · 햄스터 방송 V3')
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd,9)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
    else:
        if not ready('http://127.0.0.1:11434/api/tags'):
            env=os.environ.copy()
            env['OLLAMA_HOST']='127.0.0.1:11434'
            env['OLLAMA_MODELS']=str(runtime/'models')
            env['OLLAMA_NO_CLOUD']='1'
            with open(runtime/'ollama-launch.log','ab') as log:
                subprocess.Popen([str(runtime/'ollama'/'ollama.exe'),'serve'],env=env,
                    stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
            for _ in range(60):
                if ready('http://127.0.0.1:11434/api/tags'): break
                time.sleep(.5)
            else: raise RuntimeError('로컬 LLM 서버를 시작하지 못했습니다.')
        subprocess.Popen([str(runtime/'venv'/'Scripts'/'pythonw.exe'),str(folder/'app.py')],
                         cwd=folder,creationflags=subprocess.CREATE_NO_WINDOW)
except Exception as e:
    root=tk.Tk(); root.withdraw(); messagebox.showerror('제페토 말풍선 실행 오류',str(e)); root.destroy()
