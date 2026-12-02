from dataclasses import dataclass
import time,re,hashlib

@dataclass
class Intent:
    speak:bool
    reason:str
    category:str
    action:str='none'
    priority:int=1

class TimingEngine:
    def __init__(self,clock=time.monotonic):self.clock=clock;self.last_response=0;self.last_input=clock();self.recent={};self.addressed_until=0;self.pending={}
    def duplicate(self,event):
        now=self.clock();key=(event.speaker,event.text.strip());last=self.recent.get(key,-100)
        self.recent={k:v for k,v in self.recent.items() if now-v<20};self.recent[key]=now
        return now-last<1.2
    def spoke(self):self.last_response=self.clock();self.addressed_until=self.clock()+18

class IntentionEngine:
    def __init__(self,timing):self.timing=timing;self.idle_turn=0;self.quiet_until=0
    def classify(self,event):
        t=event.text.strip();now=self.timing.clock()
        if event.confidence<.5 or not t:return 'noise'
        if event.metadata.get('forced_endpoint') or re.search(r'(그리고|근데|왜냐하면|그게|그래서|저기|그러니까|내가|만약)$',t):return 'incomplete'
        if event.source=='direct' or event.target=='ai' or re.search(r'햄찌|햄스터|노네임|NONAME',t,re.I):return 'direct'
        if re.search('여러분|시청자|구독|좋아요|채팅창|님들',t):return 'audience'
        if re.search(r'(그리고|근데|왜냐하면|그게|그래서|저기|그러니까|내가|만약)$',t):return 'incomplete'
        if event.kind=='entry':return 'entry'
        if event.kind=='game' or re.search('이겼|졌어|죽었|승리|패배|망했|해냈',t):return 'game'
        if event.source=='chat':return 'viewer'
        if re.fullmatch(r'[아어음오에ㅋㅎ\s.!?]{1,12}',t):return 'self_talk'
        if now<self.timing.addressed_until and (len(t)>2):return 'followup'
        if re.search(r'어떻게 생각|너는|넌 |알려줘|말해봐|뭐야\?|맞아\?|왜\?',t):return 'direct'
        return 'self_talk'
    def decide(self,event,emotion):
        if event.kind=='idle':return Intent(True,'idle_ready','idle','look',0)
        self.timing.last_input=self.timing.clock()
        if self.timing.duplicate(event):return Intent(False,'duplicate','duplicate')
        cat=self.classify(event)
        if re.search('조용히|말하지 마|잠깐만|잠시만|그만 말',event.text):self.quiet_until=self.timing.clock()+60;return Intent(False,'requested_silence',cat,'nod')
        if cat=='noise':return Intent(False,'low_confidence','noise')
        if cat=='incomplete':return Intent(False,'await_continuation',cat,'think')
        if cat=='audience':return Intent(False,'addressed_to_viewers',cat,'look')
        if cat=='self_talk':return Intent(False,'self_talk',cat,'tilt')
        if cat=='game':
            urgent='cheer' if re.search('이겼|승리|해냈',event.text) else 'concerned'
            speak=self.timing.clock()-self.timing.last_response>12
            return Intent(speak,'game_reaction',cat,'cheer' if urgent=='cheer' else 'lean',2)
        if cat=='viewer' and re.fullmatch(r'[ㅋㅎ!?~. ]+',event.text):return Intent(False,'chat_emote',cat,'nod')
        return Intent(True,'addressed',cat,'wave' if cat=='entry' else 'none',3 if cat in ('direct','followup') else 1)
    def autonomous(self,silence,emotion,busy=False,mic_speaking=False,asr_busy=False,minimum=45):
        now=self.timing.clock()
        if busy or mic_speaking or asr_busy or now<self.quiet_until:return Intent(False,'busy_or_quiet','idle')
        # Intention-dependent cooldown: silence remains a valid outcome, no coin-flip LLM calls.
        floor=max(15,minimum);v=emotion['values'];threshold=floor+max(0,30*(v['fatigue']+v['tension']-v['curiosity']))
        threshold+=min(self.idle_turn,3)*floor*.5
        if silence<threshold:return Intent(False,'comfortable_silence','idle','look' if v['curiosity']>.55 else 'none')
        self.idle_turn+=1
        return Intent(True,'topic_curiosity' if v['curiosity']>.3 else 'resume_topic','idle','think',0)
