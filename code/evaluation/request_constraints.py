"""Request-text constraint checks used by the evaluator.

The parser is shared with the run-time code (agent/request_constraints.py) so both sides recognise exactly the
same templates; the evaluator applies it to the final row itself, so a breach is reported even if the run-time
verifier were bypassed.
"""
from agent.request_constraints import (  # noqa: F401
    AT_MOST_ONE, EPS, SHARED_ADS, SHARED_AT, STATED, UNCHECKED_TEMPLATES, RequestConstraint, norm, parse,
    unchecked, violations)
