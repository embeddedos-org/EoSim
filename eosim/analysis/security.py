# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Security analysis (ISO 21434, IEC 62443)."""

from dataclasses import dataclass


@dataclass
class ThreatModel:
    asset: str = ""
    threat: str = ""
    impact: str = "medium"
    likelihood: str = "medium"
    mitigation: str = ""
    status: str = "open"


class SecurityAnalyzer:
    """Automotive and industrial cybersecurity threat analysis."""

    def __init__(self):
        self.threats = []

    def add_threat(self, threat):
        self.threats.append(threat)

    def mitigate(self, asset, mitigation):
        for t in self.threats:
            if t.asset == asset and t.status == "open":
                t.mitigation = mitigation
                t.status = "mitigated"

    def risk_score(self):
        """Sum of impact x likelihood over open threats.

        Levels are matched case-insensitively; an impact other than low,
        medium, high or critical, or a likelihood other than low, medium or
        high, raises ``ValueError`` instead of being scored as medium.
        """
        impact_map = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        likelihood_map = {"low": 1, "medium": 2, "high": 3}
        total = 0
        for t in self.threats:
            if t.status == "open":
                impact = impact_map.get(str(t.impact).lower())
                likelihood = likelihood_map.get(str(t.likelihood).lower())
                if impact is None:
                    raise ValueError(
                        f"threat {t.threat!r} on {t.asset!r}: unknown impact {t.impact!r}, "
                        f"expected one of {', '.join(impact_map)}"
                    )
                if likelihood is None:
                    raise ValueError(
                        f"threat {t.threat!r} on {t.asset!r}: unknown likelihood {t.likelihood!r}, "
                        f"expected one of {', '.join(likelihood_map)}"
                    )
                total += impact * likelihood
        return total

    def report(self):
        return {
            "total_threats": len(self.threats),
            "open": sum(1 for t in self.threats if t.status == "open"),
            "mitigated": sum(1 for t in self.threats if t.status == "mitigated"),
            "risk_score": self.risk_score(),
        }
