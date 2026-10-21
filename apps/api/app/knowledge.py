from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, replace
import hashlib
import json
import re


@dataclass(frozen=True)
class SkillMeta:
    slug: str
    name: str
    domain: str
    difficulty: float
    prerequisites: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()
    misconception_codes: tuple[str, ...] = ()
    related: tuple[str, ...] = ()


def _s(slug: str, name: str, domain: str, difficulty: float, prereqs=(), aliases=(), misconceptions=(), related=()):
    return SkillMeta(slug, name, domain, difficulty, tuple(prereqs), tuple(aliases), tuple(misconceptions), tuple(related))


# Xeno Math v1 graph. Broad curriculum nodes are retained for compatibility,
# while fine-grained skills provide diagnostic resolution.
SKILLS = {
    # Number sense / arithmetic foundations
    x.slug: x for x in [
        _s("number-sense", "Number Sense", "arithmetic", .10, aliases=("numbers", "number sense")),
        _s("place-value", "Place Value", "arithmetic", .12, ("number-sense",), misconceptions=("place-value-position", "zero-placeholder")),
        _s("compare-numbers", "Comparing Numbers", "arithmetic", .13, ("place-value",)),
        _s("arithmetic", "Arithmetic", "arithmetic", .18, ("number-sense",), aliases=("basic arithmetic", "operations")),
        _s("addition", "Addition", "arithmetic", .14, ("number-sense",), misconceptions=("addition-carry",)),
        _s("subtraction", "Subtraction", "arithmetic", .17, ("addition", "place-value"), misconceptions=("subtraction-borrow",)),
        _s("multiplication", "Multiplication", "arithmetic", .20, ("addition",), misconceptions=("multiplication-as-addition",)),
        _s("division", "Division", "arithmetic", .24, ("multiplication", "subtraction"), misconceptions=("division-inverse",)),
        _s("integers", "Integers", "arithmetic", .20, ("number-sense",), aliases=("integer",)),
        _s("negative-numbers", "Negative Numbers", "arithmetic", .24, ("integers",), aliases=("negative number",), misconceptions=("negative-order", "sign-vs-operation")),
        _s("integer-addition", "Adding Integers", "arithmetic", .28, ("addition", "negative-numbers"), misconceptions=("opposite-sign-addition",)),
        _s("integer-subtraction", "Subtracting Integers", "arithmetic", .30, ("subtraction", "negative-numbers"), misconceptions=("subtract-negative",)),
        _s("order-of-operations", "Order of Operations", "arithmetic", .27, ("addition", "multiplication"), aliases=("pemdas", "bodmas"), misconceptions=("operation-precedence",)),
        _s("fractions", "Fractions", "arithmetic", .26, ("division",), aliases=("fraction",)),
        _s("equivalent-fractions", "Equivalent Fractions", "arithmetic", .29, ("fractions", "multiplication")),
        _s("simplifying-fractions", "Simplifying Fractions", "arithmetic", .31, ("equivalent-fractions", "division")),
        _s("common-denominator", "Common Denominators", "arithmetic", .34, ("equivalent-fractions",)),
        _s("fraction-addition", "Adding Fractions", "arithmetic", .38, ("common-denominator", "addition"), misconceptions=("add-denominators",)),
        _s("fraction-multiplication", "Multiplying Fractions", "arithmetic", .34, ("fractions", "multiplication")),
        _s("fraction-division", "Dividing Fractions", "arithmetic", .41, ("fraction-multiplication", "division"), misconceptions=("reciprocal-direction",)),
        _s("decimals", "Decimals", "arithmetic", .25, ("place-value", "fractions")),
        _s("percentages", "Percentages", "arithmetic", .32, ("fractions", "decimals"), aliases=("percentage", "percent")),
        _s("ratios", "Ratios", "arithmetic", .31, ("fractions", "division"), aliases=("ratio",)),
        _s("proportions", "Proportions", "arithmetic", .37, ("ratios", "fractions")),
    ]
}

SKILLS.update({x.slug: x for x in [
    # Algebra
    _s("algebraic-expressions", "Algebraic Expressions", "algebra", .34, ("arithmetic", "order-of-operations", "negative-numbers"), aliases=("algebra", "expression")),
    _s("variables", "Variables", "algebra", .30, ("algebraic-expressions",), aliases=("variable",)),
    _s("distributive-property", "Distributive Property", "algebra", .37, ("multiplication", "variables"), misconceptions=("distribution-missed-term",)),
    _s("combine-like-terms", "Combining Like Terms", "algebra", .39, ("variables", "addition"), misconceptions=("unlike-terms-combined",)),
    _s("linear-equations", "Linear Equations", "algebra", .43, ("variables", "fraction-addition"), aliases=("linear equation",)),
    _s("one-step-equations", "One-Step Equations", "algebra", .36, ("variables", "integer-addition")),
    _s("multi-step-equations", "Multi-Step Equations", "algebra", .48, ("one-step-equations", "distributive-property", "combine-like-terms")),
    _s("inequalities", "Inequalities", "algebra", .46, ("linear-equations", "negative-numbers"), misconceptions=("inequality-flip",)),
    _s("exponents", "Exponents", "algebra", .35, ("multiplication", "variables"), aliases=("exponent",)),
    _s("exponent-laws", "Exponent Laws", "algebra", .45, ("exponents",), misconceptions=("exponent-add-vs-multiply",)),
    _s("radicals", "Radicals", "algebra", .48, ("exponents",)),
    _s("polynomials", "Polynomials", "algebra", .46, ("algebraic-expressions", "exponent-laws"), aliases=("polynomial",)),
    _s("polynomial-operations", "Polynomial Operations", "algebra", .51, ("polynomials", "combine-like-terms")),
    _s("factoring", "Factoring", "algebra", .56, ("polynomials", "distributive-property"), misconceptions=("factoring-common-factor",)),
    _s("quadratics", "Quadratics", "algebra", .61, ("factoring", "linear-equations"), aliases=("quadratic",)),
    _s("quadratic-formula", "Quadratic Formula", "algebra", .63, ("quadratics", "radicals")),
    _s("systems-of-equations", "Systems of Equations", "algebra", .57, ("linear-equations",)),
]})

SKILLS.update({x.slug: x for x in [
    # Functions / coordinate reasoning
    _s("coordinate-plane", "Coordinate Plane", "functions", .29, ("negative-numbers",), aliases=("coordinates",)),
    _s("slope", "Slope", "functions", .39, ("coordinate-plane", "ratios")),
    _s("functions", "Functions", "functions", .45, ("variables", "linear-equations"), aliases=("function",)),
    _s("function-notation", "Function Notation", "functions", .49, ("functions",)),
    _s("function-evaluation", "Function Evaluation", "functions", .47, ("function-notation", "variables")),
    _s("domain-range", "Domain and Range", "functions", .53, ("functions", "inequalities")),
    _s("function-composition", "Function Composition", "functions", .59, ("function-notation", "algebraic-expressions"), aliases=("composition", "function composition"), misconceptions=("composition-as-multiplication", "incomplete-substitution")),
    _s("inverse-functions", "Inverse Functions", "functions", .64, ("function-notation", "linear-equations")),
    _s("linear-functions", "Linear Functions", "functions", .52, ("slope", "linear-equations")),
    _s("transformations", "Function Transformations", "functions", .59, ("functions", "coordinate-plane")),
    _s("sequences", "Sequences", "functions", .49, ("functions", "algebraic-expressions")),
    _s("exponential-functions", "Exponential Functions", "functions", .61, ("exponent-laws", "functions")),
    _s("logarithms", "Logarithms", "functions", .68, ("exponential-functions", "inverse-functions")),
]})

SKILLS.update({x.slug: x for x in [
    # Geometry and proof
    _s("angle-basics", "Angle Basics", "geometry", .22, ("number-sense",)),
    _s("parallel-lines", "Parallel Lines and Transversals", "geometry", .38, ("angle-basics",)),
    _s("triangle-properties", "Triangle Properties", "geometry", .39, ("angle-basics",)),
    _s("congruence", "Triangle Congruence", "geometry", .48, ("triangle-properties",)),
    _s("similarity", "Similarity", "geometry", .51, ("triangle-properties", "ratios")),
    _s("pythagorean-theorem", "Pythagorean Theorem", "geometry", .50, ("triangle-properties", "exponents", "radicals")),
    _s("area", "Area", "geometry", .34, ("multiplication", "triangle-properties")),
    _s("circles", "Circles", "geometry", .47, ("area", "angle-basics")),
    _s("volume", "Volume", "geometry", .45, ("area", "multiplication")),
    _s("coordinate-geometry", "Coordinate Geometry", "geometry", .55, ("coordinate-plane", "slope", "pythagorean-theorem")),
    _s("proof-logic", "Mathematical Proof Logic", "proof", .58, ("algebraic-expressions",), aliases=("proof", "proofs"), misconceptions=("example-is-proof", "converse-confusion")),
    _s("direct-proof", "Direct Proof", "proof", .64, ("proof-logic", "algebraic-expressions")),
    _s("proof-by-contradiction", "Proof by Contradiction", "proof", .71, ("proof-logic", "inequalities")),
    _s("induction", "Mathematical Induction", "proof", .73, ("proof-logic", "sequences")),
]})

SKILLS.update({x.slug: x for x in [
    # Trigonometry / precalculus
    _s("trigonometric-ratios", "Trigonometric Ratios", "trigonometry", .56, ("ratios", "pythagorean-theorem")),
    _s("radians", "Radians", "trigonometry", .49, ("fractions", "circles")),
    _s("unit-circle", "Unit Circle", "trigonometry", .65, ("trigonometric-ratios", "radians", "coordinate-plane")),
    _s("trig-functions", "Trigonometric Functions", "trigonometry", .69, ("unit-circle", "function-notation")),
    _s("trig-identities", "Trigonometric Identities", "trigonometry", .75, ("trig-functions", "algebraic-expressions")),
]})

SKILLS.update({x.slug: x for x in [
    # Calculus
    _s("limits-intuition", "Limit Intuition", "calculus", .58, ("functions", "domain-range"), aliases=("limits",)),
    _s("limit-laws", "Limit Laws", "calculus", .64, ("limits-intuition", "algebraic-expressions")),
    _s("continuity", "Continuity", "calculus", .66, ("limit-laws", "functions")),
    _s("derivative-intuition", "Derivative Intuition", "calculus", .65, ("slope", "limits-intuition"), aliases=("derivative", "differentiate")),
    _s("power-rule", "Power Rule", "calculus", .62, ("derivative-intuition", "exponents")),
    _s("product-rule", "Product Rule", "calculus", .70, ("power-rule", "algebraic-expressions")),
    _s("quotient-rule", "Quotient Rule", "calculus", .73, ("product-rule", "fractions")),
    _s("identify-inner-function", "Identify Inner Function", "calculus", .63, ("function-composition",)),
    _s("differentiate-inner-function", "Differentiate Inner Function", "calculus", .70, ("identify-inner-function", "power-rule")),
    _s("chain-rule", "Chain Rule", "calculus", .76, ("function-composition", "power-rule", "identify-inner-function"), aliases=("chain rule",), misconceptions=("missing-inner-derivative",)),
    _s("implicit-differentiation", "Implicit Differentiation", "calculus", .80, ("chain-rule", "algebraic-expressions")),
    _s("trig-derivatives", "Trigonometric Derivatives", "calculus", .78, ("chain-rule", "trig-functions")),
    _s("optimization", "Optimization", "calculus", .80, ("derivative-intuition", "quadratics")),
    _s("antiderivatives", "Antiderivatives", "calculus", .68, ("power-rule", "algebraic-expressions")),
    _s("definite-integral", "Definite Integral", "calculus", .74, ("antiderivatives", "limits-intuition")),
    _s("fundamental-theorem", "Fundamental Theorem of Calculus", "calculus", .79, ("definite-integral", "continuity")),
    _s("u-substitution", "U-Substitution", "calculus", .83, ("fundamental-theorem", "chain-rule", "function-composition"), aliases=("u substitution", "substitution", "integration by substitution")),
    _s("integration-by-parts", "Integration by Parts", "calculus", .85, ("product-rule", "antiderivatives")),
    _s("partial-fractions", "Partial Fractions", "calculus", .86, ("factoring", "fractions", "antiderivatives")),
]})



# Xeno Math v3 fine-grained expansion. These skills deliberately split broad
# topics into diagnostically meaningful units so the learner engine can locate
# the smallest actionable gap instead of repeatedly falling back to a broad node.
SKILLS.update({x.slug: x for x in [
    # Number systems, arithmetic fluency, fractions, ratio/proportion
    _s("counting-cardinality", "Counting and Cardinality", "arithmetic", .06, ("number-sense",)),
    _s("number-line", "Number Line", "arithmetic", .11, ("number-sense",)),
    _s("rounding", "Rounding", "arithmetic", .18, ("place-value",)),
    _s("estimation", "Estimation", "arithmetic", .20, ("rounding", "addition")),
    _s("addition-regrouping", "Addition with Regrouping", "arithmetic", .20, ("addition", "place-value"), misconceptions=("addition-carry",)),
    _s("subtraction-regrouping", "Subtraction with Regrouping", "arithmetic", .24, ("subtraction", "place-value"), misconceptions=("subtraction-borrow",)),
    _s("multiplication-facts", "Multiplication Facts", "arithmetic", .18, ("multiplication",)),
    _s("long-multiplication", "Multi-digit Multiplication", "arithmetic", .29, ("multiplication-facts", "place-value")),
    _s("division-with-remainders", "Division with Remainders", "arithmetic", .31, ("division", "place-value")),
    _s("long-division", "Long Division", "arithmetic", .38, ("division-with-remainders", "multiplication-facts")),
    _s("absolute-value", "Absolute Value", "arithmetic", .27, ("negative-numbers", "number-line")),
    _s("integer-multiplication", "Multiplying Integers", "arithmetic", .31, ("multiplication", "negative-numbers"), misconceptions=("sign-rule-multiplication",)),
    _s("integer-division", "Dividing Integers", "arithmetic", .33, ("division", "negative-numbers"), misconceptions=("sign-rule-division",)),
    _s("mixed-numbers", "Mixed Numbers", "arithmetic", .34, ("fractions", "division")),
    _s("improper-fractions", "Improper Fractions", "arithmetic", .31, ("fractions", "division")),
    _s("mixed-improper-conversion", "Mixed/Improper Conversion", "arithmetic", .38, ("mixed-numbers", "improper-fractions")),
    _s("fraction-subtraction", "Subtracting Fractions", "arithmetic", .40, ("common-denominator", "subtraction"), misconceptions=("subtract-denominators",)),
    _s("decimal-addition", "Adding and Subtracting Decimals", "arithmetic", .31, ("decimals", "place-value")),
    _s("decimal-multiplication", "Multiplying Decimals", "arithmetic", .38, ("decimals", "multiplication")),
    _s("decimal-division", "Dividing Decimals", "arithmetic", .44, ("decimals", "division")),
    _s("fraction-decimal-conversion", "Fraction–Decimal Conversion", "arithmetic", .36, ("fractions", "decimals")),
    _s("percent-conversion", "Percent/Fraction/Decimal Conversion", "arithmetic", .39, ("percentages", "fraction-decimal-conversion")),
    _s("percent-change", "Percent Change", "arithmetic", .46, ("percentages", "subtraction", "division")),
    _s("unit-rates", "Unit Rates", "arithmetic", .39, ("ratios", "division")),
    _s("proportional-reasoning", "Proportional Reasoning", "arithmetic", .45, ("proportions", "unit-rates")),

    # Algebra foundations and symbolic manipulation
    _s("evaluating-expressions", "Evaluating Expressions", "algebra", .34, ("variables", "order-of-operations")),
    _s("translating-expressions", "Translating Words to Expressions", "algebra", .38, ("variables", "algebraic-expressions"), misconceptions=("language-to-symbol",)),
    _s("inverse-operations", "Inverse Operations", "algebra", .35, ("addition", "multiplication", "variables")),
    _s("equation-balance", "Equation Balance Principle", "algebra", .38, ("variables", "inverse-operations"), misconceptions=("one-sided-operation",)),
    _s("equations-with-fractions", "Equations with Fractions", "algebra", .55, ("linear-equations", "fraction-division")),
    _s("literal-equations", "Rearranging Formulas", "algebra", .57, ("multi-step-equations", "variables")),
    _s("compound-inequalities", "Compound Inequalities", "algebra", .56, ("inequalities", "logical-connectives")),
    _s("absolute-value-equations", "Absolute Value Equations", "algebra", .58, ("absolute-value", "linear-equations")),
    _s("scientific-notation", "Scientific Notation", "algebra", .39, ("place-value", "exponents")),
    _s("negative-exponents", "Negative Exponents", "algebra", .49, ("exponent-laws", "fractions"), misconceptions=("negative-exponent-negative-value",)),
    _s("fractional-exponents", "Fractional Exponents", "algebra", .58, ("exponent-laws", "radicals")),
    _s("radical-simplification", "Simplifying Radicals", "algebra", .54, ("radicals", "factoring")),
    _s("rational-expressions", "Rational Expressions", "algebra", .64, ("polynomials", "fractions", "factoring")),
    _s("polynomial-multiplication", "Multiplying Polynomials", "algebra", .52, ("polynomial-operations", "distributive-property")),
    _s("special-products", "Special Polynomial Products", "algebra", .56, ("polynomial-multiplication",)),
    _s("greatest-common-factor", "Greatest Common Factor", "algebra", .42, ("multiplication", "polynomials")),
    _s("factoring-trinomials", "Factoring Trinomials", "algebra", .62, ("factoring", "special-products")),
    _s("completing-square", "Completing the Square", "algebra", .68, ("quadratics", "factoring-trinomials")),
    _s("quadratic-roots", "Roots of Quadratics", "algebra", .65, ("quadratics", "factoring-trinomials")),
    _s("discriminant", "Discriminant", "algebra", .63, ("quadratic-formula",)),
    _s("system-substitution", "Systems by Substitution", "algebra", .58, ("systems-of-equations", "function-evaluation")),
    _s("system-elimination", "Systems by Elimination", "algebra", .60, ("systems-of-equations", "linear-equations")),

    # Functions and analytic geometry
    _s("coordinate-quadrants", "Coordinate Quadrants", "functions", .31, ("coordinate-plane", "negative-numbers")),
    _s("distance-formula", "Distance Formula", "functions", .50, ("coordinate-plane", "pythagorean-theorem")),
    _s("midpoint-formula", "Midpoint Formula", "functions", .43, ("coordinate-plane", "fractions")),
    _s("slope-from-points", "Slope from Two Points", "functions", .45, ("slope", "integer-subtraction")),
    _s("slope-intercept-form", "Slope-Intercept Form", "functions", .48, ("slope", "linear-equations")),
    _s("function-concept", "Function as Input–Output Rule", "functions", .41, ("variables",), misconceptions=("function-as-expression-only",)),
    _s("function-mapping", "Function Mapping and Uniqueness", "functions", .46, ("function-concept",)),
    _s("piecewise-functions", "Piecewise Functions", "functions", .61, ("function-notation", "inequalities")),
    _s("graph-transformations", "Graph Transformations", "functions", .61, ("transformations", "coordinate-plane")),
    _s("inverse-function-test", "Inverse Function Test", "functions", .63, ("inverse-functions", "function-mapping")),
    _s("sequence-arithmetic", "Arithmetic Sequences", "functions", .48, ("sequences", "linear-functions")),
    _s("sequence-geometric", "Geometric Sequences", "functions", .55, ("sequences", "exponential-functions")),

    # Geometry and measurement
    _s("angle-pairs", "Angle Pairs", "geometry", .30, ("angle-basics",)),
    _s("vertical-angles", "Vertical Angles", "geometry", .34, ("angle-pairs",)),
    _s("triangle-angle-sum", "Triangle Angle Sum", "geometry", .35, ("triangle-properties", "angle-basics")),
    _s("triangle-congruence-tests", "Triangle Congruence Tests", "geometry", .52, ("congruence",)),
    _s("similar-triangle-proportions", "Similar Triangle Proportions", "geometry", .58, ("similarity", "proportional-reasoning")),
    _s("perimeter", "Perimeter", "geometry", .28, ("addition",)),
    _s("rectangle-area", "Rectangle Area", "geometry", .28, ("area", "multiplication")),
    _s("triangle-area", "Triangle Area", "geometry", .37, ("area", "fractions")),
    _s("circle-circumference", "Circle Circumference", "geometry", .43, ("circles", "multiplication")),
    _s("circle-area", "Circle Area", "geometry", .47, ("circles", "exponents")),
    _s("surface-area", "Surface Area", "geometry", .51, ("area", "volume")),
    _s("transformational-geometry", "Transformational Geometry", "geometry", .52, ("coordinate-plane", "congruence")),

    # Logic and proof foundations
    _s("statements-truth-values", "Statements and Truth Values", "proof", .40, ("number-sense",)),
    _s("logical-connectives", "Logical Connectives", "proof", .48, ("statements-truth-values",)),
    _s("implication", "Implication", "proof", .53, ("logical-connectives",)),
    _s("converse-contrapositive", "Converse and Contrapositive", "proof", .61, ("implication",), misconceptions=("converse-confusion",)),
    _s("quantifiers", "Quantifiers", "proof", .60, ("statements-truth-values",)),
    _s("counterexample", "Counterexamples", "proof", .54, ("quantifiers",), misconceptions=("example-is-proof",)),
    _s("proof-by-cases", "Proof by Cases", "proof", .67, ("direct-proof", "logical-connectives")),
    _s("induction-base-case", "Induction Base Case", "proof", .66, ("induction",)),
    _s("induction-step", "Induction Step", "proof", .72, ("induction-base-case", "implication")),

    # Trigonometry/precalculus
    _s("right-triangle-trig", "Right Triangle Trigonometry", "trigonometry", .58, ("trigonometric-ratios", "similarity")),
    _s("degrees-radians-conversion", "Degree–Radian Conversion", "trigonometry", .55, ("radians", "proportions")),
    _s("unit-circle-coordinates", "Unit Circle Coordinates", "trigonometry", .67, ("unit-circle", "coordinate-plane")),
    _s("trig-graphs", "Graphs of Trig Functions", "trigonometry", .69, ("trig-functions", "graph-transformations")),
    _s("basic-trig-identities", "Basic Trig Identities", "trigonometry", .73, ("trig-identities", "algebraic-expressions")),
    _s("trig-equations", "Trigonometric Equations", "trigonometry", .78, ("basic-trig-identities", "unit-circle")),

    # Calculus decomposition
    _s("limit-from-table", "Limits from Tables", "calculus", .54, ("limits-intuition", "function-evaluation")),
    _s("limit-from-graph", "Limits from Graphs", "calculus", .56, ("limits-intuition", "coordinate-plane")),
    _s("one-sided-limits", "One-Sided Limits", "calculus", .62, ("limits-intuition", "piecewise-functions")),
    _s("limit-factor-cancel", "Limits by Factoring/Cancellation", "calculus", .67, ("limit-laws", "factoring")),
    _s("continuity-at-point", "Continuity at a Point", "calculus", .68, ("continuity", "one-sided-limits")),
    _s("derivative-definition", "Derivative from First Principles", "calculus", .69, ("derivative-intuition", "limit-laws")),
    _s("constant-rule", "Constant Derivative Rule", "calculus", .55, ("derivative-intuition",)),
    _s("sum-rule-derivatives", "Sum Rule for Derivatives", "calculus", .58, ("power-rule", "addition")),
    _s("product-rule-structure", "Product Rule Structure", "calculus", .68, ("product-rule", "function-notation")),
    _s("quotient-rule-structure", "Quotient Rule Structure", "calculus", .71, ("quotient-rule", "fractions")),
    _s("chain-rule-outer-inner", "Outer/Inner Chain Rule Structure", "calculus", .72, ("identify-inner-function", "function-composition"), misconceptions=("missing-inner-derivative",)),
    _s("chain-rule-multiple-layers", "Multi-layer Chain Rule", "calculus", .82, ("chain-rule", "chain-rule-outer-inner")),
    _s("critical-points", "Critical Points", "calculus", .72, ("derivative-intuition", "linear-equations")),
    _s("increasing-decreasing", "Increasing/Decreasing Intervals", "calculus", .75, ("critical-points", "inequalities")),
    _s("local-extrema", "Local Extrema", "calculus", .76, ("critical-points", "increasing-decreasing")),
    _s("optimization-modeling", "Optimization Modeling", "calculus", .82, ("optimization", "algebraic-expressions")),
    _s("riemann-sums", "Riemann Sums", "calculus", .67, ("area", "sequences", "limits-intuition")),
    _s("integral-area", "Integral as Signed Area", "calculus", .70, ("riemann-sums", "negative-numbers")),
    _s("definite-integral-evaluation", "Evaluating Definite Integrals", "calculus", .76, ("definite-integral", "fundamental-theorem")),
    _s("u-substitution-recognition", "Recognizing U-Substitution Structure", "calculus", .80, ("u-substitution", "chain-rule-outer-inner"), misconceptions=("inner-function-not-recognized",)),

    # Probability/statistics as mathematics extension
    _s("data-distributions", "Data Distributions", "statistics", .35, ("number-sense",)),
    _s("mean-median-mode", "Mean, Median, and Mode", "statistics", .36, ("addition", "division", "compare-numbers")),
    _s("range-iqr", "Range and IQR", "statistics", .42, ("subtraction", "compare-numbers")),
    _s("basic-probability", "Basic Probability", "statistics", .43, ("fractions", "ratios")),
    _s("compound-probability", "Compound Probability", "statistics", .55, ("basic-probability", "multiplication")),
    _s("conditional-probability", "Conditional Probability", "statistics", .64, ("compound-probability", "fractions")),
    _s("combinations", "Combinations", "statistics", .61, ("multiplication", "fractions")),
    _s("expected-value", "Expected Value", "statistics", .60, ("basic-probability", "multiplication", "addition")),
]})

# Direction corrections from the source audit. Relations remain educator-unreviewed.
SKILLS["zero-product-property"] = _s("zero-product-property", "Zero Product Property", "algebra", .50,
    ("multiplication", "equation-balance"), misconceptions=("only-one-factor-zero",))
EDGE_CORRECTIONS = {
    "variables": ("number-sense",),
    "algebraic-expressions": ("variables", "arithmetic", "order-of-operations", "negative-numbers"),
    "one-step-equations": ("equation-balance", "integer-addition"),
    "linear-equations": ("one-step-equations", "equation-balance"),
    "functions": ("function-concept", "function-mapping"),
    "factoring": ("greatest-common-factor", "polynomial-multiplication"),
    "quadratics": ("factoring-trinomials", "zero-product-property", "linear-equations"),
    "chain-rule": ("function-composition", "power-rule", "differentiate-inner-function"),
    "area": ("multiplication",),
}
for slug, parents in EDGE_CORRECTIONS.items():
    SKILLS[slug] = replace(SKILLS[slug], prerequisites=parents)

GRAPH = {slug: list(meta.prerequisites) for slug, meta in SKILLS.items()}
NAMES = {slug: meta.name for slug, meta in SKILLS.items()}
DIFFICULTY = {slug: meta.difficulty for slug, meta in SKILLS.items()}
DOMAINS = {slug: meta.domain for slug, meta in SKILLS.items()}
RELATED = {slug: set(meta.related) for slug, meta in SKILLS.items()}

ALIASES = {}
for slug, meta in SKILLS.items():
    ALIASES[slug.replace("-", " ")] = slug
    for alias in meta.aliases:
        ALIASES[alias.lower()] = slug

# Compatibility and common natural-language variants.
ALIASES.update({
    "algebra": "algebraic-expressions",
    "fraction": "fractions",
    "quadratic": "quadratics",
    "function": "functions",
    "composition": "function-composition",
    "differentiate": "derivative-intuition",
    "derivative": "derivative-intuition",
    "limit": "limits-intuition",
    "integration": "definite-integral",
    "basic math": "arithmetic",
})

# No learner has a score until work has been observed and verified.
DEFAULT_MASTERY = {}

EDGE_WEIGHTS = {(c, p): 1.0 for c, parents in GRAPH.items() for p in parents}
EDGE_WEIGHTS.update({
    ("chain-rule", "function-composition"): .98,
    ("chain-rule", "identify-inner-function"): .96,
    ("u-substitution", "chain-rule"): .98,
    ("u-substitution", "function-composition"): .90,
})


def normalize(text: str) -> str | None:
    """Resolve a math concept without silently defaulting to an unrelated topic."""
    t = (text or "").lower().strip()
    if not t:
        return None
    if t in GRAPH:
        return t
    for alias in sorted(ALIASES, key=len, reverse=True):
        if alias and re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", t):
            return ALIASES[alias]
    return None


def explicit_target_change(text: str) -> bool:
    t = (text or "").lower()
    markers = ("switch to ", "new topic", "now learn ", "now teach me ", "instead teach", "change topic")
    return any(m in t for m in markers)


def ancestors(target: str) -> list[str]:
    out, seen, stack = [], set(), [target]
    while stack:
        node = stack.pop()
        for parent in GRAPH.get(node, []):
            if parent not in seen:
                seen.add(parent)
                out.append(parent)
                stack.append(parent)
    return out


def descendants_map() -> dict[str, set[str]]:
    children = defaultdict(set)
    for concept, parents in GRAPH.items():
        for parent in parents:
            children[parent].add(concept)
    descendants = {k: set() for k in GRAPH}
    for root in GRAPH:
        queue = deque(children[root])
        while queue:
            child = queue.popleft()
            if child in descendants[root]:
                continue
            descendants[root].add(child)
            queue.extend(children[child])
    return descendants


DESCENDANTS = descendants_map()


def prerequisite_distance(target: str, concept: str) -> int:
    if target == concept:
        return 0
    frontier = deque([(target, 0)])
    seen = {target}
    while frontier:
        node, d = frontier.popleft()
        for parent in GRAPH.get(node, []):
            if parent == concept:
                return d + 1
            if parent not in seen:
                seen.add(parent)
                frontier.append((parent, d + 1))
    return 99


def rank_gaps(
    target: str,
    mastery: dict[str, float],
    confidence: dict[str, float] | None = None,
    *,
    recently_passed: set[str] | None = None,
    recently_asked: set[str] | None = None,
) -> list[dict]:
    if target not in GRAPH:
        return []
    confidence = confidence or {}
    recently_passed = recently_passed or set()
    recently_asked = recently_asked or set()
    candidates = ancestors(target)
    ranked = []
    target_anc = set(candidates)
    for concept in candidates:
        observed = mastery.get(concept)
        mastery_value = observed if observed is not None else .5  # selection utility, never learner state
        deficit = max(0.01, 1 - mastery_value)
        importance = max(
            [EDGE_WEIGHTS.get((child, concept), .65) for child in [target, *candidates] if concept in GRAPH.get(child, [])]
            or [.55]
        )
        downstream = 1 + len(DESCENDANTS.get(concept, set()) & ({target} | target_anc))
        impact = min(1.0, .25 + downstream / max(4, len(candidates) + 1))
        distance = prerequisite_distance(target, concept)
        proximity = 1 / (1 + 0.95 * max(0, distance - 1))
        evidence_confidence = max(.15, confidence.get(concept, .2))
        evidence_factor = .35 + .65 * evidence_confidence
        info_gain = .65 + .35 * (1 - abs(mastery_value - .5) * 2)  # uncertain skills are informative
        novelty = 1.0
        if mastery_value >= .72 or concept in recently_passed:
            novelty *= .05
        if concept in recently_asked:
            novelty = 0.0
        if distance > 4 and evidence_confidence < .65:
            novelty *= .30
        score = deficit * importance * impact * proximity * evidence_factor * info_gain * novelty
        ranked.append({
            "concept": concept,
            "score": round(score, 6),
            "mastery": round(observed, 4) if observed is not None else None,
            "hypothesis_status": "unobserved" if observed is None else "performance_hypothesis",
            "deficit": round(deficit, 4),
            "importance": round(importance, 4),
            "downstream_impact": round(impact, 4),
            "confidence": round(evidence_confidence, 4),
            "distance": distance,
            "difficulty": DIFFICULTY.get(concept, .5),
            "domain": DOMAINS.get(concept, "mathematics"),
        })
    return sorted(ranked, key=lambda x: x["score"], reverse=True)


def minimal_gap_set(target: str, mastery: dict[str, float], confidence: dict[str, float] | None = None, limit: int = 2, **kwargs) -> list[dict]:
    ranked = rank_gaps(target, mastery, confidence, **kwargs)
    chosen = []
    for item in ranked:
        if item["score"] <= 0:
            continue
        c = item["concept"]
        if any(c in ancestors(x["concept"]) or x["concept"] in ancestors(c) for x in chosen):
            if chosen and item["score"] < chosen[0]["score"] * .78:
                continue
        chosen.append(item)
        if len(chosen) >= limit:
            break
    return chosen


def root_gap(target: str, mastery: dict[str, float], confidence: dict[str, float] | None = None, **kwargs) -> str | None:
    gaps = minimal_gap_set(target, mastery, confidence, 1, **kwargs)
    return gaps[0]["concept"] if gaps else None


def foundational_frontier(target: str, limit: int = 5) -> list[str]:
    """Return close, causally relevant prerequisites for self-assessment."""
    if target not in GRAPH:
        return []
    direct = list(GRAPH[target])
    extra = []
    for node in direct:
        extra.extend(GRAPH.get(node, []))
    ordered = []
    for node in direct + extra:
        if node not in ordered:
            ordered.append(node)
    return ordered[:limit]

# Non-prerequisite cross-topic relationships are useful for analogies/transfer but
# are deliberately excluded from prerequisite traversal and root-gap causality.
CROSS_TOPIC_RELATIONSHIPS = {
    "ratios": {"slope", "similarity", "trigonometric-ratios", "percentages"},
    "coordinate-plane": {"coordinate-geometry", "linear-functions", "unit-circle"},
    "functions": {"sequences", "exponential-functions", "limits-intuition"},
    "quadratics": {"optimization", "coordinate-geometry"},
    "pythagorean-theorem": {"trigonometric-ratios", "coordinate-geometry"},
    "function-composition": {"chain-rule", "inverse-functions"},
    "chain-rule": {"u-substitution", "trig-derivatives"},
    "proof-logic": {"induction", "proof-by-contradiction", "direct-proof"},
}


CURRICULUM_VERSION = "graph-v3.2-" + hashlib.sha256(json.dumps(GRAPH, sort_keys=True).encode()).hexdigest()[:12]
EDGE_RATIONALES = {
    (child, parent): {"rationale": f"{NAMES[parent]} supplies a skill used when working on {NAMES[child]}.",
                      "review_status": "pending_educator_review", "version": CURRICULUM_VERSION}
    for child, parents in GRAPH.items() for parent in parents
}
for child in EDGE_CORRECTIONS:
    for parent in GRAPH[child]:
        EDGE_RATIONALES[(child, parent)]["change_reason"] = "v3.1 audit: correct direction or connect actionable prerequisite"


def prerequisite_path(target, prerequisite):
    queue = deque([(target, [target])])
    visited = set()
    while queue:
        node, path = queue.popleft()
        if node == prerequisite: return path
        if node in visited: continue
        visited.add(node)
        queue.extend((p, path+[p]) for p in GRAPH.get(node, []))
    return []


def validate_curriculum():
    visiting, done = set(), set()
    def visit(node):
        if node in visiting: raise ValueError(f"Prerequisite cycle at {node}")
        if node not in GRAPH: raise ValueError(f"Missing prerequisite {node}")
        if node in done: return
        visiting.add(node)
        if len(set(GRAPH[node])) != len(GRAPH[node]): raise ValueError(f"Duplicate edge at {node}")
        for parent in GRAPH[node]: visit(parent)
        visiting.remove(node); done.add(node)
    for slug in GRAPH: visit(slug)
    return {"version": CURRICULUM_VERSION, "concepts": len(GRAPH),
            "edges": sum(map(len, GRAPH.values())), "cycles": 0,
            "educator_review_status": "pending", "learner_validated_edges": 0}
