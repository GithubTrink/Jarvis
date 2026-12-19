"""HTTP-Client für OpenAI-kompatible Dienste (TASK-120, DEC-006).

Verwendet wird ``httpx2`` (schon als Abhängigkeit von ``anthropic`` installiert und mit Hashes gepinnt). Der PO hat es
am 2026-12-19 als Erfüllung der Freigabe „httpx“ aus DEC-006 akzeptiert; einen Rückgriff auf ``httpx`` gibt es nicht.
"""

from __future__ import annotations

import httpx2 as httpx

__all__ = ["httpx"]
