"""Evidence-confidence scale.

Grades a relationship's supporting evidence from four observable properties
instead of an analyst's overall impression. See docs/evidence-confidence-scale.md
for the definitions and the reasoning behind them.
"""

from dataclasses import dataclass
from enum import IntEnum


class EvidenceGrade(IntEnum):
    """Ordered grades: a higher value means stronger support."""

    UNVERIFIED = 0
    WEAK = 1
    MODERATE = 2
    STRONG = 3
    CONFIRMED = 4

    @property
    def label(self) -> str:
        return self.name.capitalize()


class SourceTier(IntEnum):
    """Quality of the best source supporting a relationship."""

    NONE = 0
    UNVETTED = 1
    RELIABLE_SECONDARY = 2
    PRIMARY = 3


@dataclass(frozen=True)
class EvidenceAssessment:
    """What is known about the evidence behind one relationship.

    best_source_tier: tier of the best supporting source.
    directly_supports: the best source itself states the relationship, rather
        than implying it.
    independent_reliable_sources: sources of tier RELIABLE_SECONDARY or PRIMARY
        that do not derive from one another.
    contradicted: a reliable source disputes the relationship.
    """

    best_source_tier: SourceTier
    directly_supports: bool
    independent_reliable_sources: int
    contradicted: bool = False

    def __post_init__(self) -> None:
        if self.independent_reliable_sources < 0:
            raise ValueError("independent_reliable_sources cannot be negative")

        has_reliable_tier = self.best_source_tier >= SourceTier.RELIABLE_SECONDARY
        has_reliable_source = self.independent_reliable_sources >= 1

        if has_reliable_tier != has_reliable_source:
            raise ValueError(
                "independent_reliable_sources must be at least 1 when the best "
                "source is reliable, and 0 otherwise"
            )


def grade_evidence(assessment: EvidenceAssessment) -> EvidenceGrade:
    """Return the grade for an assessment. The first matching rule applies."""

    if assessment.best_source_tier == SourceTier.NONE:
        return EvidenceGrade.UNVERIFIED

    if assessment.contradicted:
        return EvidenceGrade.WEAK

    is_primary = assessment.best_source_tier == SourceTier.PRIMARY
    if is_primary and assessment.directly_supports:
        return EvidenceGrade.CONFIRMED

    if assessment.independent_reliable_sources >= 2 and assessment.directly_supports:
        return EvidenceGrade.STRONG

    if assessment.best_source_tier >= SourceTier.RELIABLE_SECONDARY:
        return EvidenceGrade.MODERATE

    return EvidenceGrade.WEAK
