"""Shared test setup: the budget guard is off for fake providers (unpriced test models) and reset between tests.
tests/test_budget.py switches it on explicitly."""

import pytest

from engine.llm import BudgetGuard


@pytest.fixture(autouse=True)
def _budget_guard_off():
    BudgetGuard.reset()
    BudgetGuard.enabled = False
    yield
    BudgetGuard.reset()
    BudgetGuard.enabled = True
