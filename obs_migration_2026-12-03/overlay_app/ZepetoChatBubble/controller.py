import asyncio, json, queue, threading, time
from collections import deque
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog
import webbrowser
from import_model import install_zip,load_manifest
from performance import stage
from conversation import Event, Detector, Conversation, parse_events, valid_nick, frame_is_chat
from engines.cognition import Cognition
from engines.contracts import InputEvent,Decision,Cancelled
from engines.voice import VoiceEngine

class App:
    def __init__(self,root,capture,ocr,publish):
        self.root=root; self.capture=capture; self.ocr=ocr; self.publish=publish
        self.active=False; self.enabled=False; self.idle=False; self.epoch=0; self.speech_epoch=0
        self.busy=False;self.last_reply='';self.last_error='';self.speech_source='';self.completed=0
        self.verified=0; self.sequence=0; self.mode='대기'; self.items=[]; self.guard=threading.RLock()
        self.events=queue.Queue();self.commands=queue.Queue(); self.bot=Conversation(); self.detector=Detector()
        self.tasks=queue.PriorityQueue(maxsize=16)
        self.cognition=Cognition();self.cancel=threading.Event();self.last_activity=time.monotonic();self.last_autonomy=0;self.progress={}
        self.pending_voice={};self.voice=VoiceEngine(self.voice_text,self.voice_activity,lambda text:self.events.put(('status',text)))
        root.title('NONAME · 햄스터 방송 V3'); root.geometry('880x760')
        ttk.Label(root,text='NONAME  ·  HAMSTER COMPANION',font=('맑은 고딕',19,'bold')).pack(pady=12)
        ttk.Label(root,text='OBS  http://127.0.0.1:18766/overlay  ·  720 × 1280  ·  햄스터 + 말풍선').pack()
        row=ttk.Frame(root); row.pack(pady=10)
        ttk.Button(row,text='제페토 창 인식 시작',command=self.start).pack(side='left',padx=6)
        ttk.Button(row,text='정지 / 작업 기억 초기화',command=self.stop).pack(side='left',padx=6)
        ttk.Button(row,text='설정 저장',command=self.save).pack(side='left',padx=6)
        ttk.Button(row,text='햄스터 ZIP 불러오기',command=self.import_model).pack(side='left',padx=6)
        ttk.Button(row,text='이동·표정 제어판',command=lambda:webbrowser.open('http://127.0.0.1:18766/control')).pack(side='left',padx=6)
        self.allow=tk.BooleanVar(value=False)
        ttk.Checkbutton(root,text='실제 채팅 형식을 확인했음: 자동 답변 허용 (초기값 꺼짐)',variable=self.allow,command=self.sync).pack(anchor='w',padx=20)
        self.idle_var=tk.BooleanVar(value=False)
        ttk.Checkbutton(root,text='상황을 보고 먼저 이야기 · 침묵도 허용',variable=self.idle_var,command=self.sync).pack(anchor='w',padx=20)
        voicebar=ttk.Frame(root);voicebar.pack(fill='x',padx=20,pady=4)
        ttk.Button(voicebar,text='마이크 시작',command=lambda:self.voice.start()).pack(side='left',padx=4)
        ttk.Button(voicebar,text='마이크 정지',command=self.voice.stop).pack(side='left',padx=4)
        ttk.Label(voicebar,text='로컬 음성 인식 → 말풍선 · 원음 저장/음성 출력 없음').pack(side='left',padx=8)
        settings=ttk.Frame(root); settings.pack(fill='x',padx=20,pady=8)
        ttk.Label(settings,text='수다 대기(초)').pack(side='left')
        self.delay=tk.StringVar(value='45'); ttk.Entry(settings,textvariable=self.delay,width=6).pack(side='left',padx=6)
        ttk.Label(settings,text='모델').pack(side='left'); self.model=tk.StringVar(value='qwen3.5:4b')
        ttk.Combobox(settings,textvariable=self.model,values=['qwen3.5:4b','qwen2.5:3b'],width=22,state='readonly').pack(side='left',padx=6)
        self.model_name=self.model.get(); self.idle_seconds=45
        self.status=tk.StringVar(value='방송 전 대기 · 화면 전체 캡처 기능은 제거했습니다')
        ttk.Label(root,textvariable=self.status,wraplength=800).pack(pady=6)
        ttk.Label(root,text='파서 예시: 별빛: 안녕! / 별빛님이 입장하셨습니다 · 그 외 형식은 답변하지 않음').pack()
        self.log=tk.Text(root,wrap='word',height=16,font=('맑은 고딕',11)); self.log.pack(fill='both',expand=True,padx=15,pady=10)
        ttk.Label(root,text='리허설: 실제 입장과 구분하여 [리허설]로 표시. 제페토 채팅에는 보내지 않습니다.').pack()
        tests=ttk.Frame(root); tests.pack(fill='x',padx=15,pady=10)
        self.nick=ttk.Entry(tests,width=12); self.nick.insert(0,'별빛'); self.nick.pack(side='left',padx=4)
        self.message=ttk.Entry(tests); self.message.insert(0,'안녕! 오늘 처음 왔어'); self.message.pack(side='left',fill='x',expand=True,padx=4)
        ttk.Button(tests,text='입장 테스트',command=lambda:self.test('entry')).pack(side='left',padx=4)
        ttk.Button(tests,text='대화 테스트',command=lambda:self.test('chat')).pack(side='left',padx=4)
        ttk.Button(tests,text='지금 먼저 말하기',command=lambda:self.put(Event('idle'),'direct')).pack(side='left',padx=4)
        try:
            settings=json.loads(Path(__file__).with_name('settings.json').read_text(encoding='utf-8'))
            if settings['model'] in ['qwen3.5:4b','qwen2.5:3b']:self.model.set(settings['model'])
            self.delay.set(str(max(15,min(1800,int(settings['idle_seconds'])))))
            self.idle_var.set(bool(settings.get('smalltalk',False)));self.idle=self.idle_var.get()
            self.model_name=self.model.get(); self.idle_seconds=int(self.delay.get())
        except (OSError,ValueError,KeyError):pass
        self.delay.trace_add('write',lambda *_:self.read_options())
        self.model.trace_add('write',lambda *_:self.read_options())
        threading.Thread(target=self.observe,daemon=True).start()
        threading.Thread(target=self.reply,daemon=True).start()
        threading.Thread(target=self.smalltalk,daemon=True).start()
        root.after(100,self.pump)
        root.after(1500,self.watch_model)
        root.protocol('WM_DELETE_WINDOW',self.close)
    def import_model(self,path=None):
        path=path or filedialog.askopenfilename(title='공식 Hamster.zip 선택',filetypes=[('Live2D ZIP','*.zip')])
        if not path:return
        try:
            stage.model=install_zip(path); self.status.set('햄스터 원본 모델 연결 완료 · 이동·표정 제어판에서 확인해 주세요')
        except Exception as e:self.status.set('모델 연결 실패: '+str(e))
    def watch_model(self):
        if not stage.model.get('ready'):
            path=Path.home()/'Downloads'/'Hamster.zip'
            if path.is_file():
                try:self.import_model(str(path))
                except Exception:pass
        self.root.after(5000,self.watch_model)
    def sync(self):
        with self.guard:
            new=self.allow.get()
            if self.enabled!=new:self.epoch+=1; self.detector=Detector()
            self.enabled=new; self.idle=self.idle_var.get()
        if self.enabled and self.mode=='리허설': self.stop(); self.allow.set(False)
        self.read_options();self.persist()
    def read_options(self):
        try:self.idle_seconds=max(15,min(1800,int(self.delay.get())))
        except ValueError:pass
        self.model_name=self.model.get()
    def persist(self):
        Path(__file__).with_name('settings.json').write_text(json.dumps({'model':self.model_name,'idle_seconds':self.idle_seconds,'smalltalk':self.idle},indent=2),encoding='utf-8')
    def runtime(self):
        with self.guard:
            return {'version':'human-v4','observing':self.active,'automatic_chat':self.enabled,'smalltalk':self.idle,'idle_seconds':self.idle_seconds,'model':self.model_name,'generating':self.busy,'last_reply':self.last_reply,'last_error':self.last_error,'completed':self.completed,'source':self.speech_source,'chat_verified':bool(self.verified and time.monotonic()-self.verified<6),'voice':self.voice.snapshot(),'cognition':self.cognition.snapshot(),'progress':dict(self.progress),'queue':self.tasks.qsize()}
    def direct(self,nick,text):
        if not valid_nick(nick) or not isinstance(text,str) or not 1<=len(text.strip())<=600:raise ValueError('대화 내용을 확인해 주세요')
        self.put(Event('chat',nick,text.strip()),'direct')
    def voice_activity(self,active):
        stage.listening(active)
        self.last_activity=time.monotonic()
        if active:
            self.cancel.set();self.speech_epoch+=1;self.publish('')
    def voice_text(self,text,confidence,metadata):
        now=time.monotonic();old=self.pending_voice.get('방송주')
        if old and now-old[1]<4:text=old[0]+' '+text
        source=InputEvent('speech','방송주',text,'microphone',confidence,metadata=metadata)
        if metadata.get('forced_endpoint') or self.cognition.intention.classify(source)=='incomplete':
            self.pending_voice['방송주']=(text,now);stage.perform(Decision(False,'','curious',.3,'think','speaker',1,2));return
        self.pending_voice.pop('방송주',None);self.put(source,'voice')
    def close(self):
        self.cancel.set();self.voice.stop();self.cognition.emotion.persist();self.root.destroy()
    def current(self,epoch,source):
        return (source!='monologue' or self.idle) and epoch==(self.speech_epoch if source in ('direct','monologue','voice','context') else self.epoch)
    def smalltalk(self):
        while True:
            try:
                mood=self.cognition.emotion.snapshot();stage.set_affect(mood)
                voice=self.voice.snapshot();now=time.monotonic()
                silence=now-max(self.last_activity,self.cognition.timing.last_response)
                if self.idle and not self.busy and self.tasks.empty() and time.time()>=stage.snapshot()['expires'] and now-self.last_autonomy>3:
                    intent=self.cognition.intention.autonomous(silence,mood,self.busy,voice['speaking'],voice['transcribing'],self.idle_seconds)
                    if intent.speak:self.last_autonomy=now;self.last_activity=now;self.put(Event('idle'),'monologue')
                for nick,(text,stamp) in list(self.pending_voice.items()):
                    if now-stamp>4:self.pending_voice.pop(nick,None)
            except Exception as e:self.last_error=str(e)
            time.sleep(.5)
    def save(self):
        try: self.idle_seconds=max(15,min(1800,int(self.delay.get())))
        except ValueError: self.status.set('대기 시간은 15~1800초의 숫자를 입력해 주세요'); return
        self.model_name=self.model.get()
        self.persist()
        self.status.set('설정 저장 · 먼저 수다 '+('켜짐' if self.idle else '꺼짐')+' · 시청자 채팅 답변은 별도 설정')
    def pump(self):
        try:
            for _ in range(10):
                data=self.commands.get_nowait()
                if 'seconds' in data:self.delay.set(str(data['seconds']))
                if 'voice_enabled' in data:
                    if data['voice_enabled']:self.voice.start(data.get('device'),data.get('end_silence',.65))
                    else:self.voice.stop()
                    continue
                self.idle_var.set(data['enabled']);self.sync();self.save()
                self.status.set('먼저 수다 켜짐 · 채팅이 없어도 말풍선으로 대화합니다' if self.idle else '먼저 수다 꺼짐')
        except queue.Empty:pass
        try:
            for _ in range(100):
                kind,text=self.events.get_nowait()
                if kind=='status': self.status.set(text)
                else:
                    self.log.insert('end',time.strftime('%H:%M:%S')+'  '+text+'\n'); self.log.see('end')
                    if int(self.log.index('end-1c').split('.')[0])>600: self.log.delete('1.0','100.0')
        except queue.Empty: pass
        self.root.after(100,self.pump)
    def stop(self):
        with self.guard:
            self.active=False; self.enabled=False; self.epoch+=1;self.speech_epoch+=1;self.idle=False;self.idle_var.set(False);self.mode='대기'; self.verified=0
            self.cancel.set();self.voice.stop();self.cognition.memory.reset_working();self.bot.reset(); self.detector=Detector(); self.allow.set(False); self.publish('')
            self.persist()
        self.status.set('정지 · 대기 중 답변도 폐기하고 세션 기억을 초기화했습니다')
    def start(self):
        wanted_idle=self.idle_var.get();wanted_chat=self.allow.get()
        self.active=False;self.epoch+=1;self.detector=Detector();self.idle_var.set(wanted_idle);self.idle=wanted_idle;self.allow.set(wanted_chat);self.enabled=wanted_chat
        self.save(); self.mode='방송'; self.active=True
        self.status.set('관찰 중 · 자동 응답은 실제 채팅 형식 확인 후 허용해 주세요')
    def put(self,event,rehearsal=False):
        with self.guard:
            self.sequence+=1
            if event.kind!='idle':
                self.last_activity=time.monotonic()
                if rehearsal in ('direct','voice','context'):
                    self.cancel.set();self.speech_epoch+=1
            epoch=self.speech_epoch if rehearsal in ('direct','monologue','voice','context') else self.epoch
            task=(0 if event.kind=='entry' else 2 if event.kind=='idle' else 1,self.sequence,epoch,time.monotonic(),event,rehearsal)
            try:self.tasks.put_nowait(task)
            except queue.Full:self.events.put(('log','대기열 가득 참 · 새 이벤트 생략'))
    def test(self,kind):
        if self.active:
            self.status.set('방송 관찰을 정지한 후 리허설을 실행해 주세요'); return
        self.save(); self.mode='리허설'
        nick=self.nick.get().strip()
        if kind!='idle' and not valid_nick(nick): self.status.set('닉네임 형식을 확인해 주세요'); return
        self.put(Event(kind,nick,self.message.get().strip()),True)
    def observe(self):
        while True:
            if not self.active: time.sleep(.3); continue
            epoch=self.epoch
            try:
                image=self.capture()
                lines=asyncio.run(self.ocr(image))
                # A cropped desktop or another application never qualifies as chat.
                if not frame_is_chat(lines):
                    raise ValueError('채팅 제목과 입력 안내를 함께 확인하지 못함 · 답변 차단')
                events=parse_events(lines)
                with self.guard:
                    if epoch!=self.epoch: continue
                    self.verified=time.monotonic()
                    fresh=self.detector.feed(events)
                    self.events.put(('status',f'제페토 창 확인 · 구조화 이벤트 {len(events)}개 · '+('자동 답변 허용' if self.enabled else '관찰만 진행')))
                    if self.enabled:
                        for event in fresh:
                            self.bot.last_chat=time.monotonic(); self.bot.idle_count=0
                            self.put(event)
            except Exception as e:
                with self.guard:
                    if epoch!=self.epoch:continue
                    self.verified=0; self.epoch+=1; self.detector=Detector()
                    if self.speech_source not in ('direct','monologue'):self.publish('')
                self.events.put(('status','인식 보류: '+str(e)))
            time.sleep(1.5)
    def reply(self):
        while True:
            _,seq,epoch,created,event,source=self.tasks.get()
            if not self.current(epoch,source) or time.monotonic()-created>35:continue
            if not source and (not self.enabled or time.monotonic()-self.verified>6):continue
            if event.kind=='idle' and seq!=self.sequence:continue
            cancel=threading.Event();self.cancel=cancel
            try:
                self.busy=True;self.last_error='';self.progress={};self.speech_source=source if isinstance(source,str) else 'rehearsal' if source else 'chat'
                if isinstance(event,InputEvent):perceived=event
                else:
                    origin='autonomy' if event.kind=='idle' else 'direct' if source in ('direct',True) else 'chat'
                    perceived=InputEvent(event.kind,event.nick or '방송주',event.text,origin,target='ai' if source=='direct' else 'unknown')
                self.events.put(('status','상황 판단 / 말풍선 응답 생성 중…'))
                if perceived.kind=='entry':
                    self.cognition.relationship.update(perceived);self.cognition.memory.observe(perceived)
                    greeting=self.bot.greeting(event)
                    if greeting is None:continue
                    turn=Decision(True,greeting,'happy',.5,'wave','chat',1,3)
                else:
                    turn=self.cognition.process(perceived,cancel,self.model_name,lambda p:self.progress.update(p))
                if cancel.is_set() or not self.current(epoch,source):continue
                if not source and (not self.enabled or time.monotonic()-self.verified>6):continue
                if event.kind=='idle' and seq!=self.sequence:continue
                if source is True and turn.respond:turn.text='[리허설] '+turn.text
                stage.set_affect(self.cognition.emotion.snapshot());stage.perform(turn)
                if turn.respond:
                    self.last_reply=turn.text;self.completed+=1
                    self.events.put(('log',f'{perceived.source} {perceived.speaker}: {perceived.text}\n햄찌 → {turn.text}'))
                else:self.events.put(('log','비언어 반응 / 침묵: '+self.cognition.last_reason))
                self.events.put(('status','말풍선 표시' if turn.respond else '듣고 있음 · '+self.cognition.last_reason))
            except Cancelled:self.events.put(('status','새 발언을 듣고 이전 답변 취소'))
            except Exception as e:
                self.last_error=str(e);self.events.put(('status','답변 보류: '+str(e)));self.cognition.memory.metric('error',{'type':type(e).__name__,'message':str(e)[:250]})
            finally:self.busy=False
