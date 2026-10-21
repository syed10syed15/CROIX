"""Structural checks are necessary; they do not certify pedagogical content."""
from collections import Counter
from ..knowledge import GRAPH
from .question_bank import QUESTION_BANK
from .engine import fingerprint

def audit_bank():
 all_questions=[q for qs in QUESTION_BANK.values() for q in qs]
 keys=Counter(q.key for q in all_questions)
 errors=[]
 for concept,questions in QUESTION_BANK.items():
  if concept not in GRAPH:errors.append(f'Unknown concept: {concept}')
  for q in questions:
   if q.concept_slug!=concept or not q.expected.strip() or not q.prompt.strip():errors.append(f'Invalid question: {q.key}')
 for key,count in keys.items():
  if count>1:errors.append(f'Duplicate key: {key}')
 coverage={c:{'probes':len(QUESTION_BANK.get(c,[])),'machine_gradable':sum(q.answer_kind!='conceptual' or bool(q.accepted_text) for q in QUESTION_BANK.get(c,[])),'families':sorted({q.family for q in QUESTION_BANK.get(c,[])}),'educator_reviewed':sum(q.review_status=='approved' for q in QUESTION_BANK.get(c,[]))} for c in GRAPH}
 duplicates={c:[fp for fp,n in Counter(fingerprint(q.prompt) for q in qs).items() if n>1] for c,qs in QUESTION_BANK.items()}
 return {'errors':errors,'concepts':len(GRAPH),'probes':len(all_questions),'coverage':coverage,'duplicate_prompts':{c:fps for c,fps in duplicates.items() if fps},'content_validation':'pending educator review'}

def validate_bank():
 report=audit_bank()
 if report['errors']:raise ValueError('; '.join(report['errors']))
 return report
