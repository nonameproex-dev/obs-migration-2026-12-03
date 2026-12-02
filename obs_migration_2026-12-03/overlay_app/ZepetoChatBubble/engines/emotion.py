import math,time,re
BASE={'joy':.2,'sadness':.04,'anger':.02,'interest':.4,'boredom':.08,'embarrassment':.04,'fatigue':.08,'surprise':.04,'curiosity':.4,'amusement':.15,'tension':.08,'comfort':.6}
class EmotionEngine:
    def __init__(self,memory,clock=time.time):
        self.memory=memory;self.clock=clock;s=memory.state('emotion',{})
        self.values={k:float(s.get('values',{}).get(k,v)) for k,v in BASE.items()};self.last=s.get('time',clock());self.decay()
    def decay(self):
        now=self.clock();dt=max(0,now-self.last);self.last=now
        for k,b in BASE.items():self.values[k]=b+(self.values[k]-b)*math.exp(-dt/(140 if k in ('sadness','anger','fatigue') else 75))
        return self.values
    def apply(self,event,relationship=None):
        self.decay();text=event.text;weights={}
        for pattern,changes in [
          ('이겼|승리|성공|해냈',{'joy':.35,'amusement':.15,'tension':-.15}),
          ('졌어|패배|죽었|망했',{'sadness':.2,'surprise':.15,'tension':.12}),
          ('짜증|화나|빡치|싫어',{'tension':.18,'anger':.1,'comfort':-.15}),
          ('고마|반가|좋아|안녕',{'joy':.1,'comfort':.08}),
          ('뭐야|헉|갑자기|깜짝',{'surprise':.4,'curiosity':.15}),
          ('피곤|졸려',{'fatigue':.15,'comfort':.05}),
          ('ㅋㅋ|농담|장난',{'amusement':.3,'joy':.1}),
          ('왜|궁금|어떻게|\?',{'interest':.1,'curiosity':.12}),
          ('잘생|귀엽|부끄',{'embarrassment':.2,'amusement':.12})]:
            if re.search(pattern,text):
                for k,v in changes.items():weights[k]=weights.get(k,0)+v
        closeness=(relationship or {}).get('familiarity',.1);weight=.8+closeness*.4
        for k,v in weights.items():self.values[k]=max(0,min(1,self.values[k]+v*weight))
        if event.kind!='idle':self.values['boredom']*=.6
        self.persist();return self.snapshot()
    def idle(self,seconds):
        self.decay();self.values['boredom']=max(self.values['boredom'],min(.7,seconds/600));return self.snapshot()
    def snapshot(self):
        self.decay();v=self.values
        candidates={'happy':v['joy']-.12,'sad':v['sadness'],'concerned':v['tension']*.7+v['anger']*.5,'amused':v['amusement'],'surprised':v['surprise'],'curious':(v['curiosity']+v['interest'])*.42,'shy':v['embarrassment']}
        label=max(candidates,key=candidates.get);strength=max(candidates.values())
        return {'values':{k:round(x,4) for k,x in v.items()},'label':label if strength>.2 else 'neutral','intensity':round(min(1,strength),3),'time':self.last}
    def persist(self):self.memory.save_state('emotion',{'values':self.values,'time':self.last})
