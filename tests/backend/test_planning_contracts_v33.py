import asyncio,json
from dataclasses import replace
import pytest
from pydantic import ValidationError
from app.planning.contracts import Candidate,Action,PlannerDecision,ProbeCandidate
from app.planning.context import interpret
from app.diagnostics.generation import parameter_candidate,validate_candidate,obtain_probe
from app.learner.demonstrations import repeated_groups,inferred_target
from app.planning.content import check_content


@pytest.mark.parametrize('value',[float('nan'),float('inf'),-1,101])
def test_candidate_rejects_invalid_utility(value):
    with pytest.raises(ValidationError):Candidate(action='TEACH_CONCEPT',concept='factoring',utility=value,reason='test')


def test_unknown_action_concept_and_arbitrary_extra_state_rejected():
    for data in [dict(action='MARK_MASTERED',concept='factoring'),dict(action='TEACH_CONCEPT',concept='fake-skill'),dict(action='TEACH_CONCEPT',concept='factoring',mastery=1)]:
        with pytest.raises(ValidationError):Candidate(**data,utility=5,reason='test')


def test_reported_familiarity_and_conceptual_uncertainty_are_context():
    c=interpret("I know how to distribute but I don't understand why. I have 15 minutes.",3)
    assert c.authority=='SELF_REPORTED' and c.procedural_familiarity_reported and c.conceptual_uncertainty_reported
    assert c.minutes_remaining==15 and 'mastery' not in c.model_dump()


@pytest.mark.parametrize('concept',['distributive-property','linear-equations','quadratics','factoring','multiplication','addition','division','zero-product-property','power-rule'])
def test_generated_families_have_independently_correct_answers(concept):
    c=parameter_candidate(concept,5,.7)
    assert validate_candidate(c,concept)['verified']
    assert not validate_candidate(c.model_copy(update={'expected_answer':'999'}),concept)['verified']


@pytest.mark.parametrize('source,answer',[('x*(1/x+2)','1+2*x'),('__import__("os").system("echo bad")','0'),('2*(x+y)','2*x+2*y'),('1000000*(x+1)','1000000*x+1000000')])
def test_unsafe_or_out_of_scope_generated_sources_rejected(source,answer):
    c=ProbeCandidate(target_concept='distributive-property',operation='expand',source=source,expected_answer=answer,difficulty=.5)
    assert not validate_candidate(c,'distributive-property')['verified']


def test_wrong_concept_operation_cannot_pass_using_correct_math():
    c=ProbeCandidate(target_concept='multiplication',operation='evaluate',source='2+3',expected_answer='5',difficulty=.3)
    assert not validate_candidate(c,'multiplication')['verified']
    assert not validate_candidate(c,'addition')['verified']


@pytest.mark.parametrize('n,b,variable',[(2,3,'x'),(6,4,'a'),(7,5,'t')])
def test_conceptual_rubric_generalizes_counts_and_variables(n,b,variable):
    source=f'{n}({variable}+{b})';answer=f'{n}{variable}+{n*b}'
    good=f'{n} copies of the whole quantity: {n} {variable}\'s and {n} {b}\'s, giving {answer}.'
    assert repeated_groups(good,source,answer)
    assert not repeated_groups(good.replace(f"{n} {b}'s",f"1 {b}'s"),source,answer)
    assert not repeated_groups('not '+good,source,answer)


def test_generation_verification_is_not_self_agreement():
    c=ProbeCandidate(target_concept='distributive-property',operation='expand',source='4*(x+3)',expected_answer='4*x+3',difficulty=.4)
    v=validate_candidate(c,'distributive-property')
    assert not v['verified'] and '12' in v['result']['normalized_expected']


def test_teaching_checks_reject_wrong_worked_steps_and_inline_math():
    assert check_content({'explanation':'2+2=5','worked_steps':[],'question':''})['rejected']
    assert check_content({'explanation':'','worked_steps':['3*(x+4)','3*x+4'],'question':''})['rejected']
    valid=check_content({'explanation':'Count all groups.','worked_steps':['3*(x+4)','3*x+12'],'question':''})
    assert valid['verified'] and not valid['language_verified']


def test_supported_math_goal_detection_precedes_broad_alias():
    assert inferred_target('Why is 7(z+4)=7z+28?')=='distributive-property'
    assert inferred_target('Solve 3x+5=20')=='linear-equations'
    assert inferred_target('x²-5x+6=0')=='quadratics'
