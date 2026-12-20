"""TASK-161 (F-08): Bei aktiver Notbremse bleibt der Auftrag liegen, und der Kern übernimmt ihn nach der Frist selbst
(Rückfall, Tagesnotiz), ohne dass der Arbeiter ihn anfasst."""

from __future__ import annotations

import json
from datetime import timedelta

from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.notbremse import Notbremse
from jarvis.gk.arbeiter import Arbeiter, fake_planer
from tests.test_ruecknahme import DIALOG, aufbau  # noqa: F401  (Fixture)


def test_notbremse_auftrag_bleibt_liegen_und_der_kern_uebernimmt_ihn_nach_der_frist(aufbau):  # noqa: F811
    for _ in range(3):
        aufbau.s.zuruecknehmen(aufbau.lauf_mit_aenderungen())
    assert Notbremse(aufbau.wurzel / "gk", aufbau.uhr).aktiv()
    ordner = Auftragsordner(aufbau.wurzel / "gk", aufbau.uhr)
    g = Gedaechtnis(aufbau.wurzel, aufbau.uhr, lambda t: "Es ging um Wetter.", auftraege=ordner)
    arbeiter = Arbeiter(aufbau.wurzel, aufbau.uhr, fake_planer, name="a1")
    arbeiter.herzschlag()
    g.aufraeumen(DIALOG)
    (offen,) = ordner.offen.glob("*.json")
    kennung = json.loads(offen.read_text(encoding="utf-8"))["id"]
    tag = kennung[:10]
    notiz = aufbau.wurzel / "brain" / "verlauf" / tag[:4] / f"{tag}.md"
    assert arbeiter.lauf_einmal() == 0 and offen.exists() and not notiz.exists()  # Arbeiter nimmt nichts an
    g.gk_pflege()
    assert offen.exists() and not notiz.exists()  # innerhalb der Frist übernimmt auch der Kern nichts
    aufbau.uhr.vorspulen(timedelta(seconds=ordner.frist_s + 1))  # dieselbe Tageszeit-Spanne, Notbremse gilt noch
    assert Notbremse(aufbau.wurzel / "gk", aufbau.uhr).aktiv()
    assert arbeiter.lauf_einmal() == 0  # der Arbeiter bleibt abgeschaltet, auch mit abgelaufener Frist
    g.gk_pflege()
    assert not offen.exists() and (ordner.rueckfall / offen.name).exists()  # in den Rückfall gegangen
    assert notiz.is_file() and "Wetter" in notiz.read_text(encoding="utf-8")  # Tagesnotiz vom Kern geschrieben
    eingang = (aufbau.wurzel / "brain" / "memory" / "_eingang" / "unsortiert.md").read_text(encoding="utf-8")
    assert f"{kennung} quelle: rueckfall" in eingang


def test_pruefung_nimmt_archivdateien_gegen_das_kopfschema_in_die_pflicht(tmp_path):
    """TASK-161 (F-06): Eine Datei in ``_archiv/`` mit verletztem Kopfschema fällt im Prüflauf auf."""
    from jarvis.core.gedaechtnis_schreiber import _sha
    from tests.test_operationen_teil2 import ARCHIV, A, _aufbau, _datei, _text

    s = _aufbau(tmp_path)
    kaputt = _text(tmp_path, A).replace("\ntitel:", "\nkaputt:", 1).encode("utf-8")
    archiv = _datei(tmp_path, A, ARCHIV)
    archiv.parent.mkdir(parents=True, exist_ok=True)
    archiv.write_bytes(kaputt)
    with s.lauf() as lauf:
        grund = lauf._pruefe_datei(f"{ARCHIV}/{A}.md", _sha(kaputt))
    assert grund is not None and "Kopfschema" in grund and "kaputt" not in grund
