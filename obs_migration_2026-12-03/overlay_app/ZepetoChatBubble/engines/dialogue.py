"""One streamed, cancellable Ollama request. No external provider or TTS."""
import http.client,json,time,socket
from .contracts import Decision,SCHEMA,Cancelled

class DialogueEngine:
    def __init__(self):self.last_metrics={}
    def generate(self,messages,cancel,model='qwen3.5:4b',on_progress=None):
        body={'model':model,'messages':messages,'think':False,'stream':True,'format':SCHEMA,'keep_alive':'10m',
              'options':{'num_ctx':4096,'num_predict':350,'temperature':.65,'repeat_penalty':1.1,'num_thread':4}}
        conn=http.client.HTTPConnection('127.0.0.1',11434,timeout=2);started=time.perf_counter();pieces=[];first=None;metrics={}
        import threading
        done=threading.Event()
        try:
            if cancel.is_set():raise Cancelled()
            conn.connect();conn.sock.settimeout(65)
            def watch():
                while not done.wait(.05):
                    if cancel.is_set() or time.perf_counter()-started>65:
                        try:conn.sock.shutdown(socket.SHUT_RDWR)
                        except Exception:pass
                        return
            threading.Thread(target=watch,daemon=True).start()
            conn.request('POST','/api/chat',body=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
            response=conn.getresponse()
            if response.status!=200:raise RuntimeError('Ollama '+str(response.status)+': '+response.read(400).decode(errors='replace'))
            # A separate watcher shuts down the socket so read/generation abort promptly.
            try:
                while True:
                    if cancel.is_set():raise Cancelled()
                    line=response.readline()
                    if not line:break
                    data=json.loads(line)
                    if data.get('error'):raise RuntimeError(data['error'])
                    chunk=data.get('message',{}).get('content','')
                    if chunk:
                        if first is None:first=time.perf_counter()-started
                        pieces.append(chunk)
                        if on_progress:on_progress({'received_chars':sum(map(len,pieces)),'first_token_seconds':first})
                    if data.get('done'):
                        if data.get('done_reason')=='length':raise ValueError('구조화 답변 잘림')
                        metrics={k:data.get(k) for k in ('eval_count','eval_duration','prompt_eval_count','prompt_eval_duration','load_duration')};break
            finally:done.set()
            if cancel.is_set():raise Cancelled()
            if time.perf_counter()-started>65:raise TimeoutError('LLM 응답 시간 초과')
            result=Decision.parse(json.loads(''.join(pieces)))
            self.last_metrics={**metrics,'first_token_seconds':first,'total_seconds':time.perf_counter()-started,'model':model}
            return result
        except (OSError,ValueError) as e:
            if cancel.is_set():raise Cancelled() from e
            raise
        finally:done.set();conn.close()
