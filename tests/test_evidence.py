from itertools import product

import pytest

from secrecy_mapper.evidence import (
    EvidenceAssessment,
    EvidenceGrade,
    SourceTier,
    grade_evidence,
)

P, R, U, N = (
    SourceTier.PRIMARY,
    SourceTier.RELIABLE_SECONDARY,
    SourceTier.UNVETTED,
    SourceTier.NONE,
)


@pytest.mark.parametrize(
    ("tier", "direct", "count", "contradicted", "expected"),
    [
        # Unverified: nothing supports the relationship.
        (N, False, 0, False, EvidenceGrade.UNVERIFIED),
        (N, True, 0, True, EvidenceGrade.UNVERIFIED),
        # Weak: only unvetted sources, or the evidence is disputed.
        (U, True, 0, False, EvidenceGrade.WEAK),
        (U, False, 0, False, EvidenceGrade.WEAK),
        (P, True, 1, True, EvidenceGrade.WEAK),
        (R, True, 3, True, EvidenceGrade.WEAK),
        # Moderate: reliable support that is single, indirect or both.
        (R, True, 1, False, EvidenceGrade.MODERATE),
        (R, False, 1, False, EvidenceGrade.MODERATE),
        (R, False, 3, False, EvidenceGrade.MODERATE),
        (P, False, 1, False, EvidenceGrade.MODERATE),
        (P, False, 4, False, EvidenceGrade.MODERATE),
        # Strong: two or more independent reliable sources state it directly.
        (R, True, 2, False, EvidenceGrade.STRONG),
        (R, True, 5, False, EvidenceGrade.STRONG),
        # Confirmed: a primary source states it directly.
        (P, True, 1, False, EvidenceGrade.CONFIRMED),
        (P, True, 3, False, EvidenceGrade.CONFIRMED),
    ],
)
def test_grade_boundaries(tier, direct, count, contradicted, expected):
    assessment = EvidenceAssessment(tier, direct, count, contradicted)
    assert grade_evidence(assessment) == expected


def test_grades_are_ordered():
    assert (
        EvidenceGrade.UNVERIFIED
        < EvidenceGrade.WEAK
        < EvidenceGrade.MODERATE
        < EvidenceGrade.STRONG
        < EvidenceGrade.CONFIRMED
    )
    assert EvidenceGrade.CONFIRMED.label == "Confirmed"


@pytest.mark.parametrize(
    ("tier", "count"),
    [(P, 0), (R, 0), (U, 1), (N, 2)],
)
def test_inconsistent_assessments_are_rejected(tier, count):
    with pytest.raises(ValueError):
        EvidenceAssessment(tier, True, count)


def test_negative_source_count_is_rejected():
    with pytest.raises(ValueError):
        EvidenceAssessment(R, True, -1)


def _consistent_assessments():
    for tier, direct, count, contradicted in product(
        SourceTier, (False, True), range(0, 5), (False, True)
    ):
        try:
            yield EvidenceAssessment(tier, direct, count, contradicted)
        except ValueError:
            continue


def test_contradiction_never_raises_the_grade():
    for a in _consistent_assessments():
        if a.contradicted:
            continue
        disputed = EvidenceAssessment(
            a.best_source_tier,
            a.directly_supports,
            a.independent_reliable_sources,
            contradicted=True,
        )
        assert grade_evidence(disputed) <= grade_evidence(a)


def test_an_extra_independent_source_never_lowers_the_grade():
    for a in _consistent_assessments():
        more = EvidenceAssessment(
            a.best_source_tier,
            a.directly_supports,
            a.independent_reliable_sources + 1,
            a.contradicted,
        ) if a.best_source_tier >= R else None
        if more is not None:
            assert grade_evidence(more) >= grade_evidence(a)


def test_every_grade_is_reachable():
    reached = {grade_evidence(a) for a in _consistent_assessments()}
    assert reached == set(EvidenceGrade)
