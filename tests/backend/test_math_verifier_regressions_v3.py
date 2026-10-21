import sys
sys.path.insert(0,'apps/api')
from app.math.verifier import verify_math


def test_linear_equation_bug_is_fixed_for_many_wrong_values():
    assert verify_math('x=5','x=5',kind='equation').passed
    for wrong in ('x=25','x=15','x=-5','x=0','25','15'):
        assert not verify_math(wrong,'x=5',kind='equation').passed, wrong


def test_quadratic_solution_sets_require_exact_set():
    assert verify_math('x=2, x=3','x=2, x=3',kind='equation').passed
    assert verify_math('{2,3}','x=2 or x=3',kind='equation').passed
    for wrong in ('x=-2, x=3','x=6','x=2','x=2, x=6'):
        assert not verify_math(wrong,'x=2, x=3',kind='equation').passed, wrong


def test_equivalent_symbolic_forms_and_non_equivalent_forms():
    assert verify_math('(x+1)^2','x^2+2*x+1',kind='expression').passed
    assert verify_math('(x^2-9)/(x-3)','x+3',kind='expression').passed
    assert not verify_math('(x+1)^2','x^2+1',kind='expression').passed


def test_calculus_verification_regressions():
    assert verify_math('2*x*cos(x^2)','2*x*cos(x^2)',kind='derivative',original_expression='sin(x^2)').passed
    assert not verify_math('cos(x^2)','cos(x^2)',kind='derivative',original_expression='sin(x^2)').passed
    assert verify_math('x^3/3+99','x^3/3',kind='integral').passed
