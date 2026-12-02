"""Local microphone -> Silero ONNX -> endpoint -> CPU int8 Faster Whisper.
No loopback, playback, TTS or raw audio persistence.
"""
import time,threading,queue,math,re
from collections import deque
from pathlib import Path

class Endpointer:
    def __init__(self,rate=16000,end_silence=.65,min_speech=.25,max_seconds=20):
        self.rate=rate;self.silence=end_silence;self.minimum=min_speech;self.maximum=max_seconds;self.reset()
    def reset(self):self.frames=[];self.pre=deque(maxlen=7);self.active=False;self.voiced=0;self.quiet=0;self.length=0;self.forced=False
    def feed(self,frame,prob):
        dt=len(frame)/self.rate;start=False;result=None
        if not self.active:
            self.pre.append(frame.copy())
            if prob>=.6:
                self.active=True;self.frames=list(self.pre);self.pre.clear();self.voiced=dt;self.length=len(self.frames)*dt;start=True
        else:
            self.frames.append(frame.copy());self.length+=dt
            if prob>=.35:self.voiced+=dt;self.quiet=0
            else:self.quiet+=dt
            if self.quiet>=self.silence or self.length>=self.maximum:
                import numpy as np
                forced=self.length>=self.maximum
                if self.voiced>=self.minimum:result=(np.concatenate(self.frames),forced)
                self.reset();return start,True,result
        return start,False,result

class SileroONNX:
    def __init__(self,path):
        import numpy as np,onnxruntime as ort
        self.np=np;opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(path),sess_options=opts,providers=['CPUExecutionProvider']);self.reset()
    def reset(self):self.state=self.np.zeros((2,1,128),dtype='float32');self.context=self.np.zeros((1,64),dtype='float32')
    def __call__(self,audio):
        x=self.np.asarray(audio,dtype='float32').reshape(1,-1)
        if x.shape[1]!=512:raise ValueError('VAD needs512 samples')
        inputs={'input':self.np.concatenate([self.context,x],axis=1),'state':self.state,'sr':self.np.array(16000,dtype='int64')}
        out,self.state=self.session.run(None,inputs);self.context=x[:,-64:].copy();return float(out[0][0])

class VoiceEngine:
    def __init__(self,on_text,on_activity,on_status=None,model_dir=None):
        self.root=Path(model_dir or Path(__file__).resolve().parents[3]/'work'/'zepeto'/'voice-models')
        self.on_text=on_text;self.on_activity=on_activity;self.on_status=on_status or (lambda _:None)
        self.guard=threading.RLock();self.stop_event=threading.Event();self.raw=queue.Queue(maxsize=64);self.utterances=queue.Queue(maxsize=2)
        self.stream=None;self.model=None;self.vad=None;self.generation=0
        self.state={'enabled':False,'loading':False,'speaking':False,'transcribing':False,'rms':0,'vad_probability':0,'last_text':'','error':'','device':None,'sample_rate':0,'frames':0,'dropped_frames':0,'asr_seconds':0,'audio_seconds':0,'last_endpoint':0,'forced_endpoint':False}
    @staticmethod
    def devices():
        import sounddevice as sd
        return [{'id':i,'name':d['name'],'channels':d['max_input_channels'],'sample_rate':d['default_samplerate'],'hostapi':d['hostapi'],
                 'microphone':bool(re.search('마이크|microphone|mic ',d['name'],re.I))} for i,d in enumerate(sd.query_devices()) if d['max_input_channels']>0]
    def load(self):
        if self.model is None:
            from faster_whisper import WhisperModel
            path=self.root/'faster-whisper-small'
            if not (path/'model.bin').is_file():raise RuntimeError('음성 인식 small 모델 파일 없음')
            self.model=WhisperModel(str(path),device='cpu',compute_type='int8',cpu_threads=4,num_workers=1,local_files_only=True)
        if self.vad is None:self.vad=SileroONNX(self.root/'silero_vad.onnx')
    def start(self,device=None,end_silence=.65):
        with self.guard:
            if self.state['enabled'] or self.state['loading']:return
            self.state.update(loading=True,error='');self.stop_event.clear();self.generation+=1;generation=self.generation
        def begin():
            try:
                import sounddevice as sd,numpy as np
                self.load();devices=self.devices()
                # Import resampling before opening capture so first-run SciPy import cannot overflow PCM.
                from scipy.signal import resample_poly
                choice=next((d for d in devices if d['id']==device),None) if device is not None else next((d for d in devices if d['microphone']),None)
                if not choice:raise RuntimeError('실제 마이크 입력 장치를 선택해 주세요. 스테레오 믹스는 자동 선택하지 않습니다.')
                if not choice['microphone']:raise RuntimeError('마이크 장치만 선택할 수 있습니다. 방송 소리/스테레오 믹스는 사용하지 않습니다.')
                if self.stop_event.is_set() or generation!=self.generation:return
                self.endpoint=Endpointer(end_silence=max(.4,min(1.5,end_silence)));self.vad.reset()
                self.raw=queue.Queue(maxsize=64);self.utterances=queue.Queue(maxsize=2)
                sr=int(choice['sample_rate']);channels=min(2,choice['channels'])
                def capture(data,frames,stamp,status):
                    if self.stop_event.is_set():return
                    if status:self.state['dropped_frames']+=1
                    try:self.raw.put_nowait(data.copy().mean(axis=1))
                    except queue.Full:self.state['dropped_frames']+=1
                stream=sd.InputStream(device=choice['id'],samplerate=sr,channels=channels,dtype='float32',blocksize=round(sr*.032),latency='high',callback=capture)
                stream.start()
                with self.guard:
                    if self.stop_event.is_set() or generation!=self.generation:stream.close();return
                    self.stream=stream;self.state.update(enabled=True,device=choice['id'],sample_rate=sr,loading=False)
                threading.Thread(target=self._vad_loop,args=(generation,sr),daemon=True).start()
                threading.Thread(target=self._asr_loop,args=(generation,),daemon=True).start();self.on_status('마이크 듣는 중 · 로컬 CPU 음성 인식')
            except Exception as e:
                with self.guard:self.state.update(error=str(e),enabled=False,loading=False)
                self.on_status('마이크 시작 실패: '+str(e))
        threading.Thread(target=begin,daemon=True).start()
    def stop(self):
        with self.guard:
            self.generation+=1;self.stop_event.set();stream=self.stream;self.stream=None;self.state.update(enabled=False,loading=False,speaking=False,transcribing=False)
        if stream:
            try:stream.stop();stream.close()
            except Exception:pass
        self.on_activity(False)
    def _vad_loop(self,generation,sr):
        import numpy as np
        from scipy.signal import resample_poly
        gcd=math.gcd(sr,16000);pending=np.empty(0,dtype='float32')
        while not self.stop_event.is_set() and generation==self.generation:
            try:x=self.raw.get(timeout=.2)
            except queue.Empty:continue
            if sr!=16000:x=resample_poly(x,16000//gcd,sr//gcd).astype('float32')
            pending=np.concatenate([pending,x])
            while len(pending)>=512:
                frame=pending[:512];pending=pending[512:];rms=float(np.sqrt(np.mean(frame*frame)));p=self.vad(frame) if rms>.0002 else 0.0
                self.state.update(rms=rms,vad_probability=p,frames=self.state['frames']+1)
                start,end,result=self.endpoint.feed(frame,p)
                if start:self.state['speaking']=True;self.on_activity(True)
                if end:
                    self.state['speaking']=False;self.state['last_endpoint']=time.time();self.on_activity(False)
                    if result:
                        try:self.utterances.put_nowait((result[0],result[1],time.monotonic()))
                        except queue.Full:self.state['dropped_frames']+=1
    def transcribe(self,audio):
        started=time.perf_counter()
        segments,info=self.model.transcribe(audio,language='ko',beam_size=1,best_of=1,temperature=0,condition_on_previous_text=False,
            vad_filter=False,without_timestamps=True,compression_ratio_threshold=2.2,log_prob_threshold=-1.0,no_speech_threshold=.6,
            initial_prompt='한국어 방송 대화. 햄찌, 햄스터, 노네임.')
        parts=list(segments);text=' '.join(s.text.strip() for s in parts if s.no_speech_prob<.65 and s.avg_logprob> -1.15).strip()
        score=sum(s.avg_logprob for s in parts)/max(1,len(parts));confidence=max(0,min(1,math.exp(score)))
        if not re.search('[가-힣]',text) or re.search('자막|시청해 주셔서 감사합니다|구독과 좋아요',text) or len(text)<2:text=''
        if parts and any(s.compression_ratio>2.4 for s in parts):text=''
        self.state.update(asr_seconds=time.perf_counter()-started,audio_seconds=len(audio)/16000)
        return text,confidence
    def _asr_loop(self,generation):
        while not self.stop_event.is_set() and generation==self.generation:
            try:audio,forced,stamp=self.utterances.get(timeout=.2)
            except queue.Empty:continue
            if time.monotonic()-stamp>20:continue
            self.state['transcribing']=True
            try:
                text,confidence=self.transcribe(audio)
                if generation!=self.generation:continue
                self.state.update(last_text=text,forced_endpoint=forced,error='')
                if text:self.on_text(text,confidence,{'forced_endpoint':forced,'endpoint':self.state['last_endpoint'],'asr_seconds':self.state['asr_seconds']})
            except Exception as e:self.state['error']=str(e);self.on_status('음성 인식 실패: '+str(e))
            finally:self.state['transcribing']=False
    def snapshot(self):
        with self.guard:return dict(self.state)
