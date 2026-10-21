import sys
sys.path.insert(0,'apps/api')
from app.knowledge import root_gap, ancestors

def test_chain_rule_root_gap_is_composition_when_weak():
    mastery={'function-composition':.15,'power-rule':.90,'function-notation':.85,'algebraic-expressions':.85,'functions':.85,'variables':.85,'linear-equations':.85,'fractions':.85,'arithmetic':.9,'negative-numbers':.9,'order-of-operations':.9,'integers':.9}
    confidence={k:.9 for k in mastery}
    assert root_gap('chain-rule',mastery,confidence)=='function-composition'

def test_ancestors_include_foundations():
    a=ancestors('u-substitution')
    assert 'chain-rule' in a and 'function-composition' in a and 'arithmetic' in a
