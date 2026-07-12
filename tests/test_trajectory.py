"""Unit tests for the trajectory matcher."""
from __future__ import annotations

import pytest

from eval.trajectory import match


def test_exact():
    assert match(["a", "b"], ["a", "b"])
    assert not match(["a", "b"], ["b", "a"])
    assert not match(["a"], ["a", "b"])


def test_unordered():
    assert match(["a", "b"], ["b", "a"], "unordered")
    assert not match(["a", "a"], ["a", "b"], "unordered")


def test_subset_in_order():
    assert match(["a", "x", "b", "y"], ["a", "b"], "subset")
    assert not match(["b", "a"], ["a", "b"], "subset")


def test_unknown_mode_raises():
    with pytest.raises(ValueError):
        match(["a"], ["a"], "nonsense")
