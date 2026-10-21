import asyncio
import pytest
from app.math.verifier import verify_math
from app.proofs.service import ProofService
from app.diagnostics.evaluator import evaluate_diagnostic
from app.diagnostics.question_bank import QUESTION_BY_KEY


@pytest.mark.parametrize('answer', ['__import__("os")', 'open("/etc/passwd")', 'x.__class__', '[x for x in (1,2)]', '10^10000', 'sin('+('('*30)+'x'+(')'*30)+')'])
def test_parser_rejects_code_and_excessive_work(answer):
    r=verify_math(answer,'0')
    assert not r.passed and r.status=='unknown'


def test_proof_must_reach_its_stated_goal():
    r=ProofService().verify(theorem='x=999',proof='x+x\n2*x',adapter='sympy')
    assert not r.passed


@pytest.mark.parametrize('answer,passed', [('x^2+5x+6',False),('(x+2)*(x+3)',True),('(x+3)(x+2)',True),('(x-2)*(x-3)',False)])
def test_factoring_requires_factored_form(answer,passed):
    r=asyncio.run(evaluate_diagnostic(QUESTION_BY_KEY['factor-1'],answer))
    assert r.passed is passed


@pytest.mark.parametrize('answer', ['Do not subtract 5 from both sides','subtract both','I know it','subtract 5 but only from the left side'])
def test_keywords_are_not_demonstrated_understanding(answer):
    r=asyncio.run(evaluate_diagnostic(QUESTION_BY_KEY['balance-1'],answer))
    assert r.passed is None


def test_unparseable_answer_does_not_create_misconception():
    r=asyncio.run(evaluate_diagnostic(QUESTION_BY_KEY['chain-1'],'I am unsure'))
    assert r.passed is None and r.misconception_code is None


def test_specific_error_signature_is_not_every_wrong_answer():
    wrong=asyncio.run(evaluate_diagnostic(QUESTION_BY_KEY['dist-1'],'0'))
    signature=asyncio.run(evaluate_diagnostic(QUESTION_BY_KEY['dist-1'],'3x+2'))
    assert wrong.passed is False and wrong.misconception_code is None
    assert signature.misconception_code=='distribution-missed-term'


def test_integral_checks_original_integrand_when_provided():
    assert not verify_math('x^2','x^2',kind='integral',original_expression='x').passed


def test_lean_is_unavailable_without_a_real_sandbox():
    assert not ProofService().adapters['lean'].available()

def test_unparseable_proof_transition_abstains():
    result=verify_math('', '',kind='proof_steps',proof_steps=['x+x','I think we add the terms'])
    assert result.status=='unknown'

@pytest.mark.parametrize('answer',['1*(x^2+5*x+6)','(x^2+5*x+6)^1'])
def test_factored_form_cannot_be_spoofed_with_identity_wrapper(answer):
    assert verify_math(answer,'(x+2)*(x+3)',kind='factored').status=='incorrect'
