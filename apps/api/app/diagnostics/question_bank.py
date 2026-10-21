from __future__ import annotations

from dataclasses import dataclass, asdict, replace


@dataclass(frozen=True)
class DiagnosticSpec:
    key: str
    concept_slug: str
    prompt: str
    expected: str
    answer_kind: str = "expression"
    difficulty: float = .5
    misconception_code: str | None = None
    misconception_category: str = "conceptual_misunderstanding"
    expected_keywords: tuple[str, ...] = ()  # retained as author metadata, never a grading rule
    source_expression: str | None = None
    required_form: str | None = None
    accepted_text: tuple[str, ...] = ()
    error_answers: tuple[tuple[str, str], ...] = ()
    probes_codes: tuple[str, ...] = ()
    hints: tuple[str, ...] = ()
    family: str = ""
    rubric_version: str = "rubric-v3.2.1"
    review_status: str = "pending_educator_review"
    variable: str = "x"
    evidence_kind: str = "procedural"
    generation_id: int | None = None
    assessed_concepts: tuple[str, ...] = ()


QUESTION_BANK: dict[str, list[DiagnosticSpec]] = {}


def add(q: DiagnosticSpec) -> None:
    QUESTION_BANK.setdefault(q.concept_slug, []).append(q)


# Arithmetic / number sense
for q in [
    DiagnosticSpec("pv-1", "place-value", "In 407, what value does the digit 4 represent?", "400", "numeric", .25, "place-value-position"),
    DiagnosticSpec("pv-2", "place-value", "In 3,052, what value does the digit 5 represent?", "50", "numeric", .35, "place-value-position"),
    DiagnosticSpec("add-1", "addition", "What is 38 + 27?", "65", "numeric", .25, "addition-carry", "procedural_error"),
    DiagnosticSpec("sub-1", "subtraction", "What is 402 - 187?", "215", "numeric", .4, "subtraction-borrow", "procedural_error"),
    DiagnosticSpec("mul-1", "multiplication", "What is 14 × 8?", "112", "numeric", .3, "multiplication-as-addition"),
    DiagnosticSpec("div-1", "division", "What is 84 ÷ 7?", "12", "numeric", .3, "division-inverse"),
    DiagnosticSpec("neg-1", "negative-numbers", "Which is larger: -3 or -8?", "-3", "numeric", .3, "negative-order"),
    DiagnosticSpec("intadd-1", "integer-addition", "What is -4 + 7?", "3", "numeric", .4, "opposite-sign-addition", "procedural_error"),
    DiagnosticSpec("intsub-1", "integer-subtraction", "What is 5 - (-3)?", "8", "numeric", .45, "subtract-negative", "notation_confusion"),
    DiagnosticSpec("frac-1", "fractions", "Which is larger: 1/2 or 1/3?", "1/2", "expression", .3),
    DiagnosticSpec("fracadd-1", "fraction-addition", "What is 1/3 + 1/6?", "1/2", "expression", .5, "add-denominators", "procedural_error"),
    DiagnosticSpec("fracadd-2", "fraction-addition", "What is 3/4 + 1/8?", "7/8", "expression", .55, "add-denominators", "procedural_error"),
    DiagnosticSpec("order-1", "order-of-operations", "Evaluate 2 + 3 × 4.", "14", "numeric", .35, "operation-precedence", "procedural_error"),
]: add(q)

# Algebra / functions
for q in [
    DiagnosticSpec("var-1", "variables", "If x = 5, what is x + 3?", "8", "numeric", .2),
    DiagnosticSpec("dist-1", "distributive-property", "Expand 3(x + 2).", "3*x+6", "expression", .4, "distribution-missed-term", "procedural_error"),
    DiagnosticSpec("like-1", "combine-like-terms", "Simplify 3x + 2x - 4.", "5*x-4", "expression", .4, "unlike-terms-combined", "conceptual_misunderstanding"),
    DiagnosticSpec("lin-1", "linear-equations", "Solve 3x + 5 = 20 for x.", "x=5", "equation", .45),
    DiagnosticSpec("lin-2", "linear-equations", "Solve 2x - 7 = 9 for x.", "x=8", "equation", .5),
    DiagnosticSpec("ineq-1", "inequalities", "Solve -2x > 6.", "x<-3", "equation", .6, "inequality-flip", "procedural_error"),
    DiagnosticSpec("exp-1", "exponent-laws", "Simplify x^3 * x^2.", "x^5", "expression", .4, "exponent-add-vs-multiply", "procedural_error"),
    DiagnosticSpec("factor-1", "factoring", "Factor x^2 + 5x + 6.", "(x+2)*(x+3)", "expression", .6),
    DiagnosticSpec("func-1", "function-notation", "If f(x)=3x-2, what is f(4)?", "10", "numeric", .35, "function-notation-as-multiplication", "notation_confusion"),
    DiagnosticSpec("comp-1", "function-composition", "Let f(x)=x^2 and g(x)=x+1. What is f(g(x))?", "(x+1)^2", "expression", .55, "incomplete-substitution", "conceptual_misunderstanding"),
    DiagnosticSpec("comp-2", "function-composition", "Let f(x)=2x and g(x)=x-3. What is g(f(x))?", "2*x-3", "expression", .55, "composition-as-multiplication", "conceptual_misunderstanding"),
]: add(q)

# Geometry/proof
for q in [
    DiagnosticSpec("angle-1", "angle-basics", "Angles on a straight line sum to how many degrees?", "180", "numeric", .2),
    DiagnosticSpec("tri-1", "triangle-properties", "Two angles in a triangle are 50° and 60°. What is the third angle?", "70", "numeric", .35),
    DiagnosticSpec("pyth-1", "pythagorean-theorem", "A right triangle has legs 3 and 4. What is the hypotenuse?", "5", "numeric", .4),
    DiagnosticSpec("proof-1", "proof-logic", "Is checking that 2, 4, and 6 are even enough to prove every integer divisible by 2 is even? Briefly explain.", "no", "conceptual", .55, "example-is-proof", "conceptual_misunderstanding", ("no", "example", "not proof")),
]: add(q)

# Calculus
for q in [
    DiagnosticSpec("power-1", "power-rule", "Differentiate x^4.", "4*x^3", "derivative", .45),
    DiagnosticSpec("inner-1", "identify-inner-function", "For (x^2+1)^3, what is the inner function?", "x^2+1", "expression", .45, "missing-inner-derivative"),
    DiagnosticSpec("chain-1", "chain-rule", "Differentiate (x^2+1)^3.", "6*x*(x^2+1)^2", "derivative", .65, "missing-inner-derivative", "conceptual_misunderstanding"),
    DiagnosticSpec("chain-2", "chain-rule", "Differentiate sin(x^2).", "2*x*cos(x^2)", "derivative", .7, "missing-inner-derivative", "conceptual_misunderstanding"),
    DiagnosticSpec("anti-1", "antiderivatives", "Find an antiderivative of x^2.", "x^3/3", "integral", .5),
    DiagnosticSpec("usub-1", "u-substitution", "In ∫2x(x^2+1)^5 dx, what substitution would you choose for u?", "x^2+1", "expression", .65, "inner-function-not-recognized", "transfer_failure"),
]: add(q)

QUESTION_BY_KEY = {q.key: q for qs in QUESTION_BANK.values() for q in qs}


def get_spec(question_key: str, concept_slug: str, prompt: str = "", expected: str = "") -> DiagnosticSpec:
    if question_key in QUESTION_BY_KEY:
        return QUESTION_BY_KEY[question_key]
    return DiagnosticSpec(
        key=question_key,
        concept_slug=concept_slug,
        prompt=prompt or f"Explain {concept_slug}.",
        expected=expected or "conceptual explanation",
        answer_kind="conceptual",
    )

# Xeno Math v3 expanded diagnostic bank. These probes emphasize one skill at a
# time and use alternate forms to support anti-repeat and synthesis retesting.
for q in [
    DiagnosticSpec("round-1", "rounding", "Round 4,786 to the nearest hundred.", "4800", "numeric", .30, "rounding-boundary", "procedural_error"),
    DiagnosticSpec("estimate-1", "estimation", "Estimate 198 + 403 by rounding each number to the nearest hundred.", "600", "numeric", .30),
    DiagnosticSpec("addreg-1", "addition-regrouping", "What is 587 + 468?", "1055", "numeric", .40, "addition-carry", "procedural_error"),
    DiagnosticSpec("subreg-1", "subtraction-regrouping", "What is 700 - 458?", "242", "numeric", .45, "subtraction-borrow", "procedural_error"),
    DiagnosticSpec("multfact-1", "multiplication-facts", "What is 9 × 7?", "63", "numeric", .20),
    DiagnosticSpec("longmul-1", "long-multiplication", "What is 34 × 27?", "918", "numeric", .45),
    DiagnosticSpec("rem-1", "division-with-remainders", "Divide 29 by 6. Express the result as a fraction.", "29/6", "expression", .45),
    DiagnosticSpec("longdiv-1", "long-division", "What is 936 ÷ 18?", "52", "numeric", .55),
    DiagnosticSpec("abs-1", "absolute-value", "What is |-12|?", "12", "numeric", .20, "absolute-value-sign", "conceptual_misunderstanding"),
    DiagnosticSpec("intmul-1", "integer-multiplication", "What is (-6)(-4)?", "24", "numeric", .35, "sign-rule-multiplication", "procedural_error"),
    DiagnosticSpec("intdiv-1", "integer-division", "What is -42 ÷ 7?", "-6", "numeric", .35, "sign-rule-division", "procedural_error"),
    DiagnosticSpec("mixed-1", "mixed-numbers", "Write 2 1/3 as an improper fraction.", "7/3", "expression", .35),
    DiagnosticSpec("improper-1", "improper-fractions", "Write 11/4 as a mixed number using an addition expression.", "11/4", "expression", .35),
    DiagnosticSpec("fracsub-1", "fraction-subtraction", "What is 5/6 - 1/4?", "7/12", "expression", .55, "subtract-denominators", "procedural_error"),
    DiagnosticSpec("fracmul-1", "fraction-multiplication", "What is 3/5 × 10/9?", "2/3", "expression", .45),
    DiagnosticSpec("fracdiv-1", "fraction-division", "What is 3/4 ÷ 2/5?", "15/8", "expression", .55, "reciprocal-direction", "procedural_error"),
    DiagnosticSpec("decadd-1", "decimal-addition", "What is 3.75 + 0.48?", "4.23", "numeric", .35),
    DiagnosticSpec("decmul-1", "decimal-multiplication", "What is 1.2 × 0.5?", "0.6", "numeric", .40),
    DiagnosticSpec("decdiv-1", "decimal-division", "What is 4.8 ÷ 0.6?", "8", "numeric", .45),
    DiagnosticSpec("fracdec-1", "fraction-decimal-conversion", "Write 3/8 as a decimal.", "0.375", "numeric", .40),
    DiagnosticSpec("pctconv-1", "percent-conversion", "Write 0.35 as a percentage.", "35", "numeric", .30),
    DiagnosticSpec("pctchange-1", "percent-change", "A price rises from 80 to 100. What is the percent increase? Enter the percent number.", "25", "numeric", .55),
    DiagnosticSpec("rate-1", "unit-rates", "If 5 notebooks cost 15 dollars, what is the cost per notebook?", "3", "numeric", .35),
    DiagnosticSpec("prop-1", "proportional-reasoning", "If 3 pens cost 6 dollars, how much do 8 pens cost at the same rate?", "16", "numeric", .45),

    DiagnosticSpec("evalexpr-1", "evaluating-expressions", "Evaluate 2x^2 - 3 when x=4.", "29", "numeric", .40),
    DiagnosticSpec("inverseop-1", "inverse-operations", "What operation undoes multiplication by 7? Answer with the operation name.", "division", "conceptual", .25, expected_keywords=("division", "divide")),
    DiagnosticSpec("balance-1", "equation-balance", "If x+5=12, what must you do to both sides first to isolate x?", "subtract 5", "conceptual", .35, "one-sided-operation", "conceptual_misunderstanding", ("subtract", "5", "both")),
    DiagnosticSpec("eqfrac-1", "equations-with-fractions", "Solve x/3 + 2 = 7.", "x=15", "equation", .50),
    DiagnosticSpec("literal-1", "literal-equations", "Solve A = bh for h.", "A/b", "expression", .55),
    DiagnosticSpec("abs-eq-1", "absolute-value-equations", "Solve |x| = 5. Give both solutions separated by a comma.", "x=5,x=-5", "equation", .55),
    DiagnosticSpec("sci-1", "scientific-notation", "Write 0.00052 as 5.2 × 10^n. What is n?", "-4", "numeric", .45),
    DiagnosticSpec("negexp-1", "negative-exponents", "Simplify x^-3 using only positive exponents.", "1/x^3", "expression", .50, "negative-exponent-negative-value", "conceptual_misunderstanding"),
    DiagnosticSpec("fractexp-1", "fractional-exponents", "Rewrite x^(1/2) using radical notation.", "sqrt(x)", "expression", .50),
    DiagnosticSpec("radsimp-1", "radical-simplification", "Simplify sqrt(72).", "6*sqrt(2)", "expression", .55),
    DiagnosticSpec("ratexpr-1", "rational-expressions", "Simplify (x^2-9)/(x-3), assuming x≠3.", "x+3", "expression", .65),
    DiagnosticSpec("polymul-1", "polynomial-multiplication", "Expand (x+2)(x+5).", "x^2+7*x+10", "expression", .50),
    DiagnosticSpec("specialprod-1", "special-products", "Expand (x-4)^2.", "x^2-8*x+16", "expression", .50),
    DiagnosticSpec("gcf-1", "greatest-common-factor", "Factor the greatest common factor from 12x^2 + 18x.", "6*x*(2*x+3)", "expression", .50),
    DiagnosticSpec("facttri-1", "factoring-trinomials", "Factor x^2 - 7x + 12.", "(x-3)*(x-4)", "expression", .60),
    DiagnosticSpec("quadroot-1", "quadratic-roots", "Solve x^2 - 5x + 6 = 0. Give both roots separated by a comma.", "x=2,x=3", "equation", .60),
    DiagnosticSpec("disc-1", "discriminant", "For x^2+4x+4=0, what is the discriminant b^2-4ac?", "0", "numeric", .50),
    DiagnosticSpec("sys-sub-1", "system-substitution", "Solve y=x+1 and y=2x-2. What is x?", "3", "numeric", .60),
    DiagnosticSpec("sys-elim-1", "system-elimination", "Solve x+y=7 and x-y=1. What is x?", "4", "numeric", .55),

    DiagnosticSpec("quad-1", "coordinate-quadrants", "In which quadrant is (-3, 4)? Enter the quadrant number.", "2", "numeric", .30),
    DiagnosticSpec("distform-1", "distance-formula", "Find the distance between (0,0) and (3,4).", "5", "numeric", .45),
    DiagnosticSpec("midpoint-1", "midpoint-formula", "Find the x-coordinate of the midpoint of (2,5) and (8,1).", "5", "numeric", .40),
    DiagnosticSpec("slopepts-1", "slope-from-points", "Find the slope through (1,2) and (5,10).", "2", "numeric", .45),
    DiagnosticSpec("slopeint-1", "slope-intercept-form", "In y=3x-7, what is the slope?", "3", "numeric", .30),
    DiagnosticSpec("funcconcept-1", "function-concept", "If each input has exactly one output, can the relation be a function? Answer yes or no.", "yes", "conceptual", .30, expected_keywords=("yes",)),
    DiagnosticSpec("funcmap-1", "function-mapping", "Can one input in a function map to two different outputs? Answer yes or no.", "no", "conceptual", .35, expected_keywords=("no",)),
    DiagnosticSpec("piecewise-1", "piecewise-functions", "If f(x)=x for x≥0 and f(x)=-x for x<0, what is f(-4)?", "4", "numeric", .50),
    DiagnosticSpec("invtest-1", "inverse-function-test", "Does f(x)=x^2 on all real numbers have an inverse function without restricting its domain?", "no", "conceptual", .55, expected_keywords=("no",)),
    DiagnosticSpec("arithseq-1", "sequence-arithmetic", "Find the next term: 5, 8, 11, 14, ...", "17", "numeric", .35),
    DiagnosticSpec("geoseq-1", "sequence-geometric", "Find the next term: 3, 6, 12, 24, ...", "48", "numeric", .35),

    DiagnosticSpec("anglepairs-1", "angle-pairs", "Two supplementary angles: one is 112°. What is the other?", "68", "numeric", .35),
    DiagnosticSpec("vertical-1", "vertical-angles", "If one of two vertical angles is 47°, what is the other?", "47", "numeric", .30),
    DiagnosticSpec("trisum-1", "triangle-angle-sum", "A triangle has angles 35° and 85°. Find the third angle.", "60", "numeric", .35),
    DiagnosticSpec("similar-1", "similar-triangle-proportions", "Similar triangles have corresponding sides 3→6 and 5→x. Find x.", "10", "numeric", .50),
    DiagnosticSpec("perim-1", "perimeter", "Find the perimeter of a rectangle with sides 7 and 4.", "22", "numeric", .25),
    DiagnosticSpec("rectarea-1", "rectangle-area", "Find the area of a 9 by 5 rectangle.", "45", "numeric", .25),
    DiagnosticSpec("triarea-1", "triangle-area", "Find the area of a triangle with base 10 and height 6.", "30", "numeric", .35),
    DiagnosticSpec("circum-1", "circle-circumference", "A circle has radius 3. Give its circumference in terms of pi.", "6*pi", "expression", .40),
    DiagnosticSpec("circlearea-1", "circle-area", "A circle has radius 4. Give its area in terms of pi.", "16*pi", "expression", .40),

    DiagnosticSpec("truth-1", "statements-truth-values", "Is the statement '2+2=5' true or false?", "false", "conceptual", .15, expected_keywords=("false",)),
    DiagnosticSpec("logic-1", "logical-connectives", "For P AND Q to be true, must both P and Q be true?", "yes", "conceptual", .35, expected_keywords=("yes", "both")),
    DiagnosticSpec("impl-1", "implication", "If P→Q and P is true, what must be true?", "Q", "conceptual", .45, expected_keywords=("q", "conclusion")),
    DiagnosticSpec("contra-1", "converse-contrapositive", "What is the contrapositive of 'if P then Q'?", "if not Q then not P", "conceptual", .55, "converse-confusion", "conceptual_misunderstanding", ("not q", "not p")),
    DiagnosticSpec("quant-1", "quantifiers", "To disprove 'for all real x, x^2>0', is one counterexample enough?", "yes", "conceptual", .45, expected_keywords=("yes", "counterexample")),
    DiagnosticSpec("counter-1", "counterexample", "Give a counterexample to 'all prime numbers are odd'.", "2", "numeric", .40),
    DiagnosticSpec("indbase-1", "induction-base-case", "For a claim about all integers n≥1, which n is normally checked first in the base case?", "1", "numeric", .35),

    DiagnosticSpec("rtri-1", "right-triangle-trig", "In a right triangle, opposite=3 and hypotenuse=5. What is sin(theta)?", "3/5", "expression", .45),
    DiagnosticSpec("degrad-1", "degrees-radians-conversion", "Convert 180 degrees to radians.", "pi", "expression", .40),
    DiagnosticSpec("unitcoord-1", "unit-circle-coordinates", "What is the x-coordinate on the unit circle at angle 0?", "1", "numeric", .30),
    DiagnosticSpec("trigid-1", "basic-trig-identities", "Simplify sin(x)^2 + cos(x)^2.", "1", "numeric", .45),
    DiagnosticSpec("trigeq-1", "trig-equations", "On [0, 2*pi), solve sin(x)=0. Give the number of solutions.", "2", "numeric", .55),

    DiagnosticSpec("limtable-1", "limit-from-table", "If f(x) approaches 5 from both sides as x approaches 2, what is lim f(x) as x→2?", "5", "numeric", .35),
    DiagnosticSpec("oneside-1", "one-sided-limits", "If lim x→0- f(x)=2 and lim x→0+ f(x)=3, does the two-sided limit exist?", "no", "conceptual", .50, expected_keywords=("no", "does not", "dne")),
    DiagnosticSpec("limcancel-1", "limit-factor-cancel", "Evaluate lim x→2 (x^2-4)/(x-2).", "4", "numeric", .55),
    DiagnosticSpec("contpoint-1", "continuity-at-point", "If lim x→a f(x)=7 and f(a)=7, does this satisfy the value-equality condition for continuity?", "yes", "conceptual", .45, expected_keywords=("yes",)),
    DiagnosticSpec("derdef-1", "derivative-definition", "The derivative is the limit of what kind of quotient?", "difference quotient", "conceptual", .45, expected_keywords=("difference", "quotient")),
    DiagnosticSpec("constder-1", "constant-rule", "Differentiate 9 with respect to x.", "0", "numeric", .25),
    DiagnosticSpec("sumder-1", "sum-rule-derivatives", "Differentiate x^3 + x^2.", "3*x^2+2*x", "derivative", .45),
    DiagnosticSpec("prodstruct-1", "product-rule-structure", "Differentiate x^2*sin(x).", "2*x*sin(x)+x^2*cos(x)", "derivative", .65),
    DiagnosticSpec("quotstruct-1", "quotient-rule-structure", "Differentiate x/(x+1).", "1/(x+1)^2", "derivative", .70),
    DiagnosticSpec("chainstruct-1", "chain-rule-outer-inner", "For sqrt(3x+1), identify the inner expression.", "3*x+1", "expression", .45),
    DiagnosticSpec("chainmulti-1", "chain-rule-multiple-layers", "Differentiate sin((x^2+1)^3).", "6*x*(x^2+1)^2*cos((x^2+1)^3)", "derivative", .82),
    DiagnosticSpec("crit-1", "critical-points", "For f'(x)=2x-6, what x-value is critical?", "3", "numeric", .45),
    DiagnosticSpec("incdec-1", "increasing-decreasing", "If f'(x)>0 on an interval, is f increasing or decreasing there?", "increasing", "conceptual", .35, expected_keywords=("increasing",)),
    DiagnosticSpec("extrema-1", "local-extrema", "If f' changes from positive to negative at x=2, is x=2 a local max or min?", "maximum", "conceptual", .45, expected_keywords=("max", "maximum")),
    DiagnosticSpec("riemann-1", "riemann-sums", "Using one rectangle of width 2 and height 3, what area contribution is added to a Riemann sum?", "6", "numeric", .35),
    DiagnosticSpec("intarea-1", "integral-area", "If f(x) is below the x-axis on [a,b], is its signed integral contribution positive or negative?", "negative", "conceptual", .40, expected_keywords=("negative",)),
    DiagnosticSpec("defint-1", "definite-integral-evaluation", "Evaluate integral from 0 to 2 of x dx.", "2", "numeric", .50),
    DiagnosticSpec("usubrec-1", "u-substitution-recognition", "In ∫cos(3x+1) dx, what natural inner expression would you choose for u?", "3*x+1", "expression", .50),

    DiagnosticSpec("mean-1", "mean-median-mode", "Find the mean of 2,4,6,8.", "5", "numeric", .30),
    DiagnosticSpec("range-1", "range-iqr", "Find the range of 3,7,10,12.", "9", "numeric", .30),
    DiagnosticSpec("prob-1", "basic-probability", "A fair die is rolled. What is P(rolling a 6)?", "1/6", "expression", .35),
    DiagnosticSpec("compoundprob-1", "compound-probability", "Two fair coins are tossed. What is P(two heads)?", "1/4", "expression", .45),
    DiagnosticSpec("condprob-1", "conditional-probability", "If P(A and B)=0.2 and P(B)=0.5, what is P(A|B)?", "0.4", "numeric", .60),
    DiagnosticSpec("comb-1", "combinations", "How many ways can you choose 2 people from 4?", "6", "numeric", .50),
    DiagnosticSpec("ev-1", "expected-value", "A game pays 10 with probability 0.2 and 0 otherwise. What is the expected payout?", "2", "numeric", .45),
]:
    add(q)

# Rebuild after expansion.
QUESTION_BY_KEY = {q.key: q for qs in QUESTION_BANK.values() for q in qs}


# Independently answerable alternate probes for the initial learning-loop focus.
for i, (a, b) in enumerate(((1, 4), (2, 5), (3, 7), (-2, 5), (-3, -6), (4, 9)), 2):
    add(DiagnosticSpec(f"factor-{i}", "factoring", f"Factor x^2 + ({a+b})x + ({a*b}).",
        f"(x+({a}))*(x+({b}))", difficulty=.55, source_expression=f"x^2+({a+b})*x+({a*b})", required_form="factored", family="monic_trinomial"))
    add(DiagnosticSpec(f"facttri-{i}", "factoring-trinomials", f"Factor x^2 + ({a+b})x + ({a*b}).",
        f"(x+({a}))*(x+({b}))", difficulty=.6, source_expression=f"x^2+({a+b})*x+({a*b})", required_form="factored", family="monic_trinomial"))
    add(DiagnosticSpec(f"quad-{i}", "quadratics", f"Solve x^2 - ({a+b})x + ({a*b}) = 0. Give all real roots.",
        f"x={a},x={b}", "equation", .6, source_expression=f"x^2-({a+b})*x+({a*b})=0", family="quadratic_roots"))
for i, (a, b) in enumerate(((2,3),(4,5),(5,7),(3,8)),2):
    add(DiagnosticSpec(f"dist-{i}", "distributive-property", f"Expand {a}(x+{b}).", f"{a}*x+{a*b}",
        source_expression=f"{a}*(x+{b})", error_answers=((f"{a}*x+{b}","distribution-missed-term"),),
        probes_codes=("distribution-missed-term",), hints=("Multiply the outside number by each term inside the parentheses.",), family="distribute_linear"))
    add(DiagnosticSpec(f"lin-{i+1}", "linear-equations", f"Solve {a}x+{b}={a*b+b}.", f"x={b}", "equation", .5,
        source_expression=f"{a}*x+{b}={a*b+b}", family="linear_two_step",
        hints=(f"Subtract {b} from both sides first.", f"Next divide both sides by {a}.")))
    add(DiagnosticSpec(f"balance-{i}", "equation-balance", f"Starting with x+{b}={a+b}, subtract {b} from BOTH sides. What is x?",
        str(a), "numeric", .35, probes_codes=("one-sided-operation",), family="balance_subtract"))
    add(DiagnosticSpec(f"comp-{i+1}", "function-composition", f"If f(x)={a}x and g(x)=x+{b}, find f(g(x)).",
        f"{a}*(x+{b})", source_expression=f"{a}*(x+{b})", family="compose_linear",
        error_answers=((f"{a}*x*(x+{b})","composition-as-multiplication"),), probes_codes=("composition-as-multiplication",),
        hints=("Replace every input x in f with the entire expression g(x).",)))
for i, (a,b) in enumerate(((1,4),(2,5),(3,8),(5,12)),3):
    add(DiagnosticSpec(f"fracadd-{i}", "fraction-addition", f"Calculate {a}/{b} + 1/{2*b}.", f"{2*a+1}/{2*b}",
        error_answers=((f"{a+1}/{3*b}", "add-denominators"),), probes_codes=("add-denominators",),
        hints=("Use a common denominator, then add the numerators only.",), family="unlike_fraction_sum"))
for i, a in enumerate((2,3,4,5),3):
    add(DiagnosticSpec(f"chain-{i}", "chain-rule", f"Differentiate (x^{a}+1)^2.", f"{2*a}*x^{a-1}*(x^{a}+1)", "derivative", .65,
        source_expression=f"(x^{a}+1)^2", error_answers=((f"2*(x^{a}+1)","missing-inner-derivative"),),
        probes_codes=("missing-inner-derivative",), hints=("Differentiate the outer function, then multiply by the derivative of the inner function.",), family="chain_polynomial"))

OVERRIDES = {
    "factor-1": dict(source_expression="x^2+5*x+6", required_form="factored", family="monic_trinomial",
        error_answers=(("(x-2)*(x-3)","factor-signs"),), probes_codes=("factor-signs",),
        hints=("Find two numbers whose product is 6 and whose sum is 5.", "Write one linear factor for each of those numbers.")),
    "facttri-1": dict(source_expression="x^2-7*x+12", required_form="factored", family="monic_trinomial"),
    "gcf-1": dict(source_expression="12*x^2+18*x", required_form="factored", family="common_factor"),
    "dist-1": dict(source_expression="3*(x+2)", error_answers=(("3*x+2","distribution-missed-term"),),
        probes_codes=("distribution-missed-term",), hints=("Multiply 3 by x and also by 2.",), family="distribute_linear"),
    "fracadd-1": dict(error_answers=(("2/9","add-denominators"),), probes_codes=("add-denominators",), family="unlike_fraction_sum",
        hints=("Rewrite one third using denominator 6. Add the numerators and keep the denominator.",)),
    "fracadd-2": dict(error_answers=(("4/12","add-denominators"),), probes_codes=("add-denominators",), family="unlike_fraction_sum"),
    "chain-1": dict(source_expression="(x^2+1)^3", error_answers=(("3*(x^2+1)^2","missing-inner-derivative"),), probes_codes=("missing-inner-derivative",), family="chain_polynomial"),
    "chain-2": dict(source_expression="sin(x^2)", error_answers=(("cos(x^2)","missing-inner-derivative"),), probes_codes=("missing-inner-derivative",), family="chain_trigonometric"),
    "lin-1": dict(source_expression="3*x+5=20", hints=("Subtract 5 from both sides.", "Then divide both sides by 3."), family="linear_two_step"),
    "lin-2": dict(source_expression="2*x-7=9", hints=("Add 7 to both sides.", "Then divide both sides by 2."), family="linear_two_step"),
    "quadroot-1": dict(source_expression="x^2-5*x+6=0", family="quadratic_roots"),
    "power-1": dict(source_expression="x^4"),
    "anti-1": dict(source_expression="x^2"),
    "proof-1": dict(accepted_text=()),  # yes/no alone does not demonstrate proof reasoning
    "balance-1": dict(accepted_text=("subtract 5 from both sides", "subtract five from both sides"), probes_codes=("one-sided-operation",)),
    "inverseop-1": dict(accepted_text=("division", "divide by 7", "division by 7")),
    "contra-1": dict(accepted_text=("if not q then not p",)),
    "derdef-1": dict(accepted_text=("difference quotient",)),
    "impl-1": dict(accepted_text=("q", "q is true")),
    "rem-1": dict(required_form=None),
}
for concept, questions in list(QUESTION_BANK.items()):
    decorated = []
    for q in questions:
        changes = OVERRIDES.get(q.key, {})
        if concept == "distributive-property" and q.answer_kind == "expression":
            changes = {**changes, "required_form": "expanded"}
        if q.answer_kind == "conceptual" and q.expected in {"yes","no","true","false","increasing","maximum","negative"} and q.key != "proof-1":
            changes = {"accepted_text": (q.expected,), **changes}
        if not q.family and "family" not in changes: changes = {"family": q.concept_slug, **changes}
        decorated.append(replace(q, **changes))
    QUESTION_BANK[concept] = decorated
QUESTION_BY_KEY = {q.key: q for qs in QUESTION_BANK.values() for q in qs}
