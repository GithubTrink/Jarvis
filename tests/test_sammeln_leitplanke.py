"""Die Testsammlung darf die echte Nutzerkonfiguration nicht lesen (TASK-184, F-01, SEC-F-92).

Mehrere Testmodule laden die Konfiguration schon beim Import. Zu diesem Zeitpunkt greift die Umlenkung der
XDG-Verzeichnisse aus ``conftest.py`` (Fixture) noch nicht; ``pytest_configure`` muss sie deshalb für die Sammlung
selbst setzen. Dieses Modul hält den Wert beim Import fest, also während der Sammlung.
"""

from __future__ import annotations

import os
from pathlib import Path

from tests.leitplanken import ECHTE_PFADE

XDG_CONFIG_BEIM_SAMMELN = os.environ.get("XDG_CONFIG_HOME")


def test_sammeln_nutzt_ein_leeres_temporaeres_konfigurationsverzeichnis() -> None:
    assert XDG_CONFIG_BEIM_SAMMELN, "XDG_CONFIG_HOME war beim Einsammeln nicht gesetzt"
    pfad = Path(XDG_CONFIG_BEIM_SAMMELN)
    for echt in ECHTE_PFADE:
        assert pfad != echt and not pfad.is_relative_to(echt) and not echt.is_relative_to(pfad)
    assert pfad.name != "jarvis"
    assert (pfad.stat().st_mode & 0o077) == 0, "Verzeichnis muss 0700 haben"
