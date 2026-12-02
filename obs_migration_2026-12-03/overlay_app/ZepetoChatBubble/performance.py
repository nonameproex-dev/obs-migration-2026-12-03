"""Presentation only: emotion/gesture beats and 9:16 layout controls."""
import json, math, random, re, threading, time
from pathlib import Path
EMOTIONS=('neutral','happy','amused','curious','surprised','concerned','sad','proud','shy')
GESTURES=('nod','tilt','bounce','wave','sway','lean','shake','look','sniff','groom','stretch','dance','cheer','sleep','peek','bow','think')
RIG_RANGES={
    **{k:(-30,30) for k in ('ParamAngleX','ParamAngleY','ParamAngleZ','ParamArmLA','ParamArmRA')},
    **{k:(0,1) for k in ('ParamEyeLOpen','ParamEyeROpen','ParamEyeLSmile','ParamEyeRSmile','ParamMouthOpenY','ParamCheek','ParamBreath')},
    **{k:(-1,1) for k in ('ParamEyeBallX','ParamEyeBallY','ParamMouthForm','ParamBrowLY','ParamBrowRY','ParamBrowLX','ParamBrowRX','ParamBrowLAngle','ParamBrowRAngle','ParamBrowLForm','ParamBrowRForm')},
    **{k:(-10,10) for k in ('ParamEarL','ParamEarR','ParamWiskersL','ParamWhiskersR','ParamBodyAngleX','ParamBodyAngleY','ParamBodyAngleZ','ParamTale')},
    'ParamBaseY':(0,10)
}
class Stage:
    def __init__(self):
        self.lock=threading.RLock(); self.serial=0
        self.layout={'x':.78,'y':.79,'size':.25,'roam':False,'visible':True,'speed':1.0,'pose_manual':False,'auto_actions':True,'pose':{}}
        self.file=Path(__file__).with_name('stage-settings.json')
        try:self.configure(json.loads(self.file.read_text(encoding='utf-8')),save=False)
        except (ValueError,OSError,TypeError):pass
        self.turn={'id':0,'text':'','expires':0,'beats':[],'started':0}
        self.model={'ready':False,'url':None}
        self.affect={'label':'neutral','intensity':.3,'values':{}}
        self.reaction={'id':0,'expires':0,'action':'none'};self.presence={'listening':False}
    def set_affect(self,affect):
        with self.lock:self.affect=dict(affect)
    def listening(self,enabled):
        with self.lock:self.presence['listening']=bool(enabled)
    def perform(self,decision):
        with self.lock:
            if decision.respond:
                self.publish(decision.text,decision.emotion,decision.action if decision.action!='none' else 'nod')
                for beat in self.turn['beats']:beat.update(intensity=decision.intensity,gaze=decision.gaze)
            else:
                self.serial+=1;now=time.time();self.reaction={'id':self.serial,'started':now,'expires':now+decision.duration,'action':decision.action,'emotion':decision.emotion,'intensity':decision.intensity,'gaze':decision.gaze,'duration':decision.duration}
    def configure(self,data,save=True):
        with self.lock:
            for k in ('x','y','size','speed'):
                if k in data:
                    val=float(data[k])
                    if not math.isfinite(val):raise ValueError('좌표는 유한한 숫자여야 합니다')
                    lo,hi=(.14,.42) if k=='size' else (.3,2) if k=='speed' else (0,1)
                    self.layout[k]=max(lo,min(hi,val))
            for k in ('roam','visible','pose_manual','auto_actions'):
                if k in data:
                    if not isinstance(data[k],bool):raise ValueError('잘못된 스위치 값')
                    self.layout[k]=data[k]
            if 'pose' in data:
                if not isinstance(data['pose'],dict):raise ValueError('파라미터 형식 오류')
                pose={}
                for key,value in data['pose'].items():
                    if key not in RIG_RANGES:raise ValueError('지원하지 않는 파라미터')
                    val=float(value)
                    if not math.isfinite(val):raise ValueError('파라미터 값 오류')
                    lo,hi=RIG_RANGES[key];pose[key]=max(lo,min(hi,val))
                self.layout['pose']=pose
            if save:self.file.write_text(json.dumps(self.layout,indent=2),encoding='utf-8')
    def publish(self,text,emotion=None,gesture=None):
        with self.lock:
            self.serial+=1; now=time.time()
            chunks=[s.strip() for s in re.split(r'(?<=[.!?。！？])\s+|\n+',text) if s.strip()] or []
            beats=[]; offset=0
            for i,line in enumerate(chunks[:8]):
                e=emotion if emotion in EMOTIONS else self.classify(line)
                choices={'happy':['cheer','wave','dance','bow'],'amused':['dance','bounce','groom'],'concerned':['lean','nod'],
                         'sad':['lean','look'],'curious':['think','peek','sniff'],'surprised':['bounce','shake']}.get(e,['nod','tilt','stretch','peek'])
                g=gesture if i==0 and gesture in GESTURES else choices[(self.serial+i)%len(choices)]
                duration=max(3,min(12,len(line)*.11+1.5))
                beats.append({'text':line,'emotion':e,'gesture':g,'offset':offset,'duration':duration})
                offset+=duration
            self.turn={'id':self.serial,'text':text,'started':now,'expires':now+offset,'beats':beats}
    def classify(self,text):
        for words,emotion in [('고생|피곤|힘들|괜찮|위로','concerned'),('미안|슬프|아쉽','sad'),('놀랐|진짜\?|헉|대박','surprised'),('ㅋㅋ|ㅎㅎ|웃|재밌','amused'),('반가|어서|환영|좋아|고마','happy')]:
            if re.search(words,text):return emotion
        return 'curious' if '?' in text or '까' in text else 'neutral'
    def snapshot(self):
        with self.lock:return {**self.turn,'layout':dict(self.layout),'model':dict(self.model),'affect':dict(self.affect),'reaction':dict(self.reaction),'presence':dict(self.presence),'stage':{'width':720,'height':1280}}

stage=Stage()
