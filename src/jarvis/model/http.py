"""HTTP-Client für OpenAI-kompatible Dienste (TASK-120, DEC-006).

Verwendet wird ``httpx2`` (schon als Abhängigkeit von ``anthropic`` installiert und mit Hashes gepinnt). Der PO hat es
am 2026-12-19 als Erfüllung der Freigabe „httpx“ aus DEC-006 akzeptiert; einen Rückgriff auf ``httpx`` gibt es nicht.
"""

from __future__ import annotations

from typing import Any

import httpx2 as httpx


def neuer_client(timeout: Any, transport: Any = None) -> Any:
    """Client ohne Umgebungseinflüsse: kein ``netrc``, keine Proxy-Variablen, keine Weiterleitungen (SEC-F-16)."""
    return httpx.Client(timeout=timeout, transport=transport, follow_redirects=False, trust_env=False)


__all__ = ["httpx", "neuer_client"]
