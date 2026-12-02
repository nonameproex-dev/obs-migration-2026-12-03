import time,re
class RelationshipEngine:
    def __init__(self,memory):self.memory=memory
    def get(self,speaker):
        return self.memory.relation(speaker) or {'familiarity':.05,'trust':.45,'comfort':.35,'interest':.4,'interactions':0,'last_interaction':0}
    def update(self,event):
        r=self.get(event.speaker);now=self.memory.clock()
        # Repetition cannot manufacture intimacy on every audio frame.
        if now-r['last_interaction']>=2:
            r['familiarity']=min(1,r['familiarity']+.012);r['comfort']=min(1,r['comfort']+.007);r['interactions']+=1
        if re.search('고마|괜찮|반가',event.text):r['trust']=min(1,r['trust']+.015)
        if re.search('꺼져|멍청|닥쳐',event.text):r['comfort']=max(0,r['comfort']-.08);r['trust']=max(0,r['trust']-.025)
        r['interest']=min(1,.35+min(len(event.text)/200,.3));r['last_interaction']=now
        self.memory.save_relation(event.speaker,r);return r
    def style(self,speaker):
        r=self.get(speaker)
        if speaker=='방송주':return '방송주에게는 자연스러운 반말. 매번 호칭을 붙이지 않는다.'
        return '익숙한 단골: 편한 반말과 가벼운 장난, 존중 유지.' if r['familiarity']>.35 else '아직 낯선 시청자: 짧고 부드럽게, 거친 장난/지나친 친한 척 금지.'
