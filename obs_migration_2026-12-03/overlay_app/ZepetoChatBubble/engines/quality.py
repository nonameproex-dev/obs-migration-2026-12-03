import re,difflib
from collections import deque
class QualityEngine:
    def __init__(self):self.recent=deque(maxlen=12);self.questions=deque(maxlen=3)
    def check(self,decision,evidence,event):
        if not decision.respond:return decision
        text=decision.text.strip()
        text=re.sub(r'^(?:좋은 질문(?:이야|이에요|입니다)[.! ]*|무엇을 도와(?:드릴까요|줄까)[? ]*)','',text).strip()
        if not text or not re.search('[가-힣]',text):raise ValueError('한국어 대화가 아님')
        if re.search(r'[\u3400-\u9fff\u3040-\u30ff]|<\/?think>|```|\{\s*"|\b(system|assistant)\s*:',text,re.I):raise ValueError('내부 출력 또는 혼합 언어')
        if any(ord(c)<32 and c not in '\n\t' for c in text):raise ValueError('제어문자')
        if re.search(r'좋은 질문|무엇을 도와|도움이 되었|요약하자면|결론적으로|힘내세요',text):raise ValueError('상투적 안내 문구')
        if event.kind=='idle' and re.search(r'너.{0,8}(지쳤|피곤하|기다렸)|네가.{0,8}(말했|좋아하)',text):raise ValueError('없는 사용자 상태 추측')
        if not evidence and re.search(r'전에.{0,15}말했|지난번.{0,20}(같이|기억)|우리.{0,10}했잖',text):raise ValueError('근거 없는 과거 기억')
        normalized=re.sub(r'\W','',text)
        if any(difflib.SequenceMatcher(None,normalized,re.sub(r'\W','',old)).ratio()>.87 for old in list(self.recent)[-6:]):raise ValueError('최근 답변 반복')
        if text.endswith('?') and len(self.questions)>=2 and all(list(self.questions)[-2:]):
            # Keep the actual statement, omit a trailing optional question if available.
            parts=re.split(r'(?<=[.!])\s+',text)
            if len(parts)>1:text=' '.join(parts[:-1])
            elif event.kind=='idle':raise ValueError('자율 질문 연속 제한')
        if len(text)>200 and not re.search('설명|자세히|어떻게|왜|방법',event.text):raise ValueError('일상 대화가 너무 김')
        decision.text=text;return decision
    def commit(self,text):self.recent.append(text);self.questions.append(text.endswith('?'))
