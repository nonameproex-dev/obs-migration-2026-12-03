from dataclasses import dataclass,field,asdict
import time,uuid
from jsonschema import Draft202012Validator
from performance import GESTURES,EMOTIONS

GAZES=('speaker','chat','game','away','center')
@dataclass(frozen=True)
class InputEvent:
    kind:str
    speaker:str='방송주'
    text:str=''
    source:str='direct'
    confidence:float=1.0
    target:str='unknown'
    timestamp:float=field(default_factory=time.time)
    id:str=field(default_factory=lambda:uuid.uuid4().hex)
    metadata:dict=field(default_factory=dict)

SCHEMA={'type':'object','additionalProperties':False,'properties':{
 'respond':{'type':'boolean'},'text':{'type':'string','maxLength':600},
 'emotion':{'type':'string','enum':list(EMOTIONS)},'intensity':{'type':'number','minimum':0,'maximum':1},
 'action':{'type':'string','enum':['none',*GESTURES]},'gaze':{'type':'string','enum':list(GAZES)},
 'priority':{'type':'integer','minimum':0,'maximum':3},'duration':{'type':'number','minimum':.5,'maximum':12},
 'remember':{'type':'boolean'}},'required':['respond','text','emotion','intensity','action','gaze','priority','duration','remember']}
VALIDATOR=Draft202012Validator(SCHEMA)
@dataclass
class Decision:
    respond:bool=False
    text:str=''
    emotion:str='neutral'
    intensity:float=.3
    action:str='none'
    gaze:str='speaker'
    priority:int=1
    duration:float=2.5
    remember:bool=False
    @classmethod
    def parse(cls,data):
        VALIDATOR.validate(data)
        if not data['respond'] and data['text']:raise ValueError('silent decision cannot contain text')
        if data['respond'] and not data['text'].strip():raise ValueError('spoken decision needs text')
        return cls(**data)
    def dict(self):return asdict(self)

class Cancelled(Exception):pass
