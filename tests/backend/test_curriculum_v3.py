import sys
sys.path.insert(0,'apps/api')
from app.knowledge import GRAPH, SKILLS, ancestors, rank_gaps
from app.diagnostics.question_bank import QUESTION_BANK, QUESTION_BY_KEY


def test_graph_is_large_fine_grained_and_all_prereqs_exist():
    assert len(SKILLS) >= 200
    assert all(parent in GRAPH for parents in GRAPH.values() for parent in parents)
    for required in ('addition-regrouping','equation-balance','factoring-trinomials','chain-rule-multiple-layers','conditional-probability','induction-step'):
        assert required in GRAPH


def test_graph_has_no_prerequisite_cycles():
    visiting=set(); done=set()
    def visit(node):
        if node in done: return
        assert node not in visiting, f'cycle at {node}'
        visiting.add(node)
        for p in GRAPH[node]: visit(p)
        visiting.remove(node);done.add(node)
    for node in GRAPH: visit(node)


def test_diagnostic_bank_is_large_and_unique():
    total=sum(len(v) for v in QUESTION_BANK.values())
    assert total >= 130
    assert len(QUESTION_BY_KEY)==total
    assert len(QUESTION_BANK)>=120


def test_chain_rule_never_needs_unrelated_deep_arithmetic_when_close_gaps_exist():
    mastery={k:.9 for k in GRAPH}; conf={k:.8 for k in GRAPH}
    mastery['function-composition']=.2; mastery['identify-inner-function']=.25
    ranked=rank_gaps('chain-rule',mastery,conf)
    assert ranked[0]['concept'] in {'function-composition','identify-inner-function'}

def test_current_bank_has_valid_keys_and_reports_unreviewed_coverage():
    from app.diagnostics.validation import validate_bank
    report=validate_bank()
    assert not report['errors']
    assert report['coverage']['factoring']['machine_gradable']>=4
    assert report['content_validation']=='pending educator review'
