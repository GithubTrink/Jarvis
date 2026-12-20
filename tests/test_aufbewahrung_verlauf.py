"""TASK-143 / DEC-008: Aufbewahrung „Verlauf gelöscht“ – Papierkorb 30 Tage, Erststand, ehrliche Antwort."""

from __future__ import annotations

from jarvis.core.gedaechtnis_schreiber import AUFBEWAHRUNG_TAGE
from tests.test_gedaechtnis import frage, gd
from tests.test_gedaechtnis_schreiber import schreiber
from tests.test_orchestrator import bauen, gueltig


def test_aufbewahrung_ist_30_tage():
    assert AUFBEWAHRUNG_TAGE == 30


def test_antwort_auf_verlauf_loeschen_nennt_papierkorb_und_frist(tmp_path):
    g, _ = gd(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    frage(o, "Wie wird das Wetter?")
    o.pflege(erzwingen=True)
    antwort = frage(o, "Lösche den Verlauf von heute")[0]
    assert "Papierkorb" in antwort and "30 Tage" in antwort and "wiederherstell" in antwort
    assert antwort.startswith("Verlauf gelöscht")


def test_antwort_ohne_verlauf_verspricht_keinen_papierkorb(tmp_path):
    g, _ = gd(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    assert frage(o, "Lösche den Verlauf von heute") == ["Dazu gibt es keinen Verlauf."]


def test_geloeschter_verlauf_liegt_im_papierkorb_und_bleibt_30_tage(tmp_path):
    s, uhr = schreiber(tmp_path)
    (tmp_path / "verlauf").mkdir()
    (tmp_path / "verlauf" / "2026-12-17.md").write_text("Notiz\n", encoding="utf-8")
    with s.lauf() as lauf:
        assert lauf.entferne("verlauf/2026-12-17.md")
    korb = tmp_path / "brain" / ".gk" / "papierkorb" / lauf.id
    uhr.vorspulen(29 * 86400)
    s.bereinige()
    assert (korb / "verlauf" / "2026-12-17.md").exists()  # innerhalb der Frist wiederherstellbar
    uhr.vorspulen(2 * 86400)
    s.bereinige()
    assert not korb.exists()  # danach endgültig weg


def test_erststand_wird_nie_durch_die_bereinigung_geloescht(tmp_path):
    (tmp_path / "memory").mkdir()
    (tmp_path / "memory" / "MEMORY.md").write_text("Alt.\n", encoding="utf-8")
    s, uhr = schreiber(tmp_path)
    with s.lauf():
        pass
    erst = tmp_path / "brain" / ".gk" / "versionen" / "erststand" / "memory" / "MEMORY.md"
    assert erst.exists()
    uhr.vorspulen(400 * 86400)
    s.bereinige()
    assert erst.read_text(encoding="utf-8") == "Alt.\n"


# ── DEC-010 / SEC-F-37 / F-03: „Lösche den Verlauf“ nimmt den Wortlaut des Tages mit ──────────────────────────

def _verlauf_mit_wortlaut(tmp_path):
    import json

    from jarvis.core.gedaechtnis import Gedaechtnis
    from jarvis.core.verlauf import Verlauf
    from tests.hilfen import SimulierteUhr
    from tests.test_dialog import START

    uhr = SimulierteUhr(START)
    g = Gedaechtnis(tmp_path, uhr, lambda t: "x")
    v = Verlauf(tmp_path, uhr)
    v.protokolliere("user", "Mein Kontostand bei der Sparkasse ist peinlich")
    v.neuer_abschnitt()
    tag = uhr.jetzt().date().isoformat()
    (tmp_path / "verlauf").mkdir(exist_ok=True)
    (tmp_path / "verlauf" / f"{tag}.md").write_text("Notiz zum Kontostand\n", encoding="utf-8")
    assert json.loads((tmp_path / "wortlaut" / f"{tag}.jsonl").read_text(encoding="utf-8").splitlines()[0])
    return g, v, uhr, tag


def test_nach_verlauf_loeschen_ist_der_wortlaut_nicht_mehr_auffindbar(tmp_path):
    g, v, _, tag = _verlauf_mit_wortlaut(tmp_path)
    assert "Wortlaut" in v.suchen("Kontostand")[0]
    assert g.verlauf_loeschen("heute") is True
    assert not (tmp_path / "wortlaut" / f"{tag}.jsonl").exists()
    assert not (tmp_path / "wortlaut" / f"{tag}.abschnitt").exists()
    assert v.suchen("Kontostand")[0] == ""
    assert v.zeigen("heute")[0] == ""


def test_geloeschter_wortlaut_liegt_30_tage_im_papierkorb_und_wird_dann_endgueltig_geloescht(tmp_path):
    g, v, uhr, tag = _verlauf_mit_wortlaut(tmp_path)
    assert g.verlauf_loeschen("heute") is True
    korb = next((tmp_path / "brain" / ".gk" / "papierkorb").iterdir())
    assert "Kontostand" in (korb / "wortlaut" / f"{tag}.jsonl").read_text(encoding="utf-8")
    uhr.vorspulen(29 * 86400)
    g._schreiber.bereinige()
    assert (korb / "wortlaut" / f"{tag}.jsonl").exists()  # innerhalb der Frist wiederherstellbar
    uhr.vorspulen(2 * 86400)
    g._schreiber.bereinige()
    assert not korb.exists()  # danach endgültig weg


def test_verlauf_loeschen_nur_mit_wortlaut_zaehlt_als_geloescht(tmp_path):
    g, v, _, tag = _verlauf_mit_wortlaut(tmp_path)
    (tmp_path / "verlauf" / f"{tag}.md").unlink()
    assert g.verlauf_loeschen("heute") is True
    assert g.verlauf_loeschen("heute") is False


def test_verlauf_loeschen_laesst_wortlaut_anderer_tage_unberuehrt(tmp_path):
    g, v, uhr, tag = _verlauf_mit_wortlaut(tmp_path)
    andere = tmp_path / "wortlaut" / "2026-12-01.jsonl"
    andere.write_text('{"text": "alt"}\n', encoding="utf-8")
    g.verlauf_loeschen("heute")
    assert andere.exists()


def test_wortlaut_symlink_wird_nicht_verfolgt_und_nicht_bewegt(tmp_path):
    g, v, _, tag = _verlauf_mit_wortlaut(tmp_path)
    ziel = tmp_path / "ausserhalb.txt"
    ziel.write_text("fremd\n", encoding="utf-8")
    datei = tmp_path / "wortlaut" / f"{tag}.jsonl"
    datei.unlink()
    datei.symlink_to(ziel)
    g.verlauf_loeschen("heute")
    assert ziel.read_text(encoding="utf-8") == "fremd\n"
    assert not list((tmp_path / "brain" / ".gk" / "papierkorb").rglob("*.jsonl"))


def test_erststand_enthaelt_nie_wortlaut_und_bleibt_dauerhaft(tmp_path):
    g, v, uhr, tag = _verlauf_mit_wortlaut(tmp_path)
    g.verlauf_loeschen("heute")
    erst = tmp_path / "brain" / ".gk" / "versionen" / "erststand"
    assert erst.is_dir() and not (erst / "wortlaut").exists()
    uhr.vorspulen(400 * 86400)
    g._schreiber.bereinige()
    assert erst.is_dir()  # DEC-010 Nr. 2: Erststand bleibt dauerhaft


def test_antwort_sagt_nur_zutreffendes_ueber_wortlaut_und_sicherungen(tmp_path):
    g, _ = gd(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    frage(o, "Wie wird das Wetter?")
    o.pflege(erzwingen=True)
    antwort = frage(o, "Lösche den Verlauf von heute")[0]
    assert "Wortlaut" in antwort and "Papierkorb" in antwort and "30 Tage" in antwort
    assert "Sicherungsständen" in antwort and "rotieren" in antwort
    assert "Erststand" not in antwort  # der Wortlaut steht nie im Erststand


# ── SEC-F-46: nach „Lösche den Verlauf von heute“ darf der gelöschte Inhalt nicht zurückkommen ─────────────────

def _fasse_wortlaut(text: str) -> str:
    """Fake-Zusammenfasser: gibt den Gesprächstext wieder und merkt sich Geheimes."""
    zeilen = f"Es ging um: {text}"
    return zeilen + ("\nMERKEN: Geheimnis Sparkasse Kontostand" if "Kontostand" in text else "")


def _lauf_mit_geheimnis(tmp_path, **kw):
    from jarvis.core.verlauf import Verlauf
    from tests.test_gedaechtnis import gd

    g, uhr = gd(tmp_path, _fasse_wortlaut, **kw)
    v = Verlauf(tmp_path, uhr)
    o, fake, *_ = bauen(gueltig("Das ist peinlich."), gueltig("Heute ist es sonnig."), gedaechtnis=g, verlauf=v)
    frage(o, "Mein Kontostand bei der Sparkasse ist peinlich")
    return o, fake, g, v, uhr


def _profil_text(tmp_path) -> str:
    return "".join(p.read_text(encoding="utf-8") for p in (tmp_path / "memory").rglob("*.md")
                   if p.is_file()) if (tmp_path / "memory").is_dir() else ""


def test_nach_loeschen_kommt_der_inhalt_nicht_ueber_pflege_zurueck(tmp_path):
    o, fake, g, v, _ = _lauf_mit_geheimnis(tmp_path)
    antwort = frage(o, "Lösche den Verlauf von heute")[0]
    assert "Verlauf gelöscht" in antwort
    frage(o, "Wie wird das Wetter?")
    o.pflege(erzwingen=True)
    assert "Kontostand" not in v.zeigen("heute")[0]
    assert "Kontostand" not in v.suchen("Sparkasse")[0]
    assert "Geheimnis" not in _profil_text(tmp_path)


def test_nach_loeschen_steht_der_inhalt_nicht_mehr_im_modellkontext(tmp_path):
    o, fake, *_ = _lauf_mit_geheimnis(tmp_path)
    frage(o, "Lösche den Verlauf von heute")
    frage(o, "Wie wird das Wetter?")
    texte = " ".join(n.text for n in fake.anfragen[-1].prompt.nachrichten)
    assert "Kontostand" not in texte and "Sparkasse" not in texte


def test_nach_loeschen_von_gestern_bleibt_heutiger_dialog_erhalten(tmp_path):
    o, fake, g, v, uhr = _lauf_mit_geheimnis(tmp_path)
    frage(o, "Lösche den Verlauf von gestern")  # gestern hat keinen Inhalt im Dialog
    frage(o, "Wie wird das Wetter?")
    texte = " ".join(n.text for n in fake.anfragen[-1].prompt.nachrichten)
    assert "Kontostand" in texte


def test_nach_loeschen_von_gestern_wird_dialog_von_gestern_verworfen(tmp_path):
    o, fake, g, v, uhr = _lauf_mit_geheimnis(tmp_path)
    uhr.vorspulen(86400)  # Mitternacht ohne Aufräumen: der Dialog stammt noch von „gestern“
    frage(o, "Lösche den Verlauf von gestern")
    frage(o, "Wie wird das Wetter?")
    texte = " ".join(n.text for n in fake.anfragen[-1].prompt.nachrichten)
    assert "Kontostand" not in texte
    o.pflege(erzwingen=True)
    assert "Geheimnis" not in _profil_text(tmp_path)


def test_offener_arbeiterauftrag_des_geloeschten_tages_wird_verworfen(tmp_path):
    from jarvis.core.gedaechtnis import Gedaechtnis
    from jarvis.core.gk_auftrag import Auftragsordner
    from jarvis.core.verlauf import Verlauf
    from tests.hilfen import SimulierteUhr
    from tests.test_dialog import START

    uhr = SimulierteUhr(START)
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    ordner.herzschlag_schreiben()
    g = Gedaechtnis(tmp_path, uhr, _fasse_wortlaut, auftraege=ordner)
    o, *_ = bauen(gueltig("Peinlich."), gueltig("Sonnig."), gedaechtnis=g, verlauf=Verlauf(tmp_path, uhr))
    frage(o, "Mein Kontostand bei der Sparkasse ist peinlich")
    o.pflege(erzwingen=True)  # legt einen Auftrag für den Arbeiter ab
    tag = uhr.jetzt().date().isoformat()
    assert list((tmp_path / "gk" / "auftraege" / "offen").glob(f"{tag}-*.json"))
    frage(o, "Lösche den Verlauf von heute")
    assert not list((tmp_path / "gk" / "auftraege" / "offen").glob(f"{tag}-*.json"))
    assert ordner.nimm() is None
    uhr.vorspulen(3600)
    g.gk_pflege()  # auch der Rückfall schreibt nichts mehr
    assert "Kontostand" not in _profil_text(tmp_path) and "Geheimnis" not in _profil_text(tmp_path)
    assert not list((tmp_path / "verlauf").glob("*.md")) if (tmp_path / "verlauf").is_dir() else True


def test_auftraege_werden_noch_unter_der_schreibsperre_verworfen(tmp_path):
    """K-01: Ein Arbeiter darf zwischen Löschen und Verwerfen nicht an die Sperre kommen und neu schreiben."""
    from jarvis.core.gedaechtnis import Gedaechtnis
    from jarvis.core.gedaechtnis_schreiber import SperreBelegt, schreibsperre
    from jarvis.core.gk_auftrag import Auftragsordner
    from tests.hilfen import SimulierteUhr
    from tests.test_dialog import START

    uhr = SimulierteUhr(START)
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    gesehen: list[bool] = []
    echt = ordner.verwirf_tag

    def verwirf(tag):
        try:
            with schreibsperre(tmp_path, frist=0.2):
                gesehen.append(False)  # Sperre war frei: Aufruf lief außerhalb
        except SperreBelegt:
            gesehen.append(True)
        return echt(tag)

    ordner.verwirf_tag = verwirf  # type: ignore[method-assign]
    g = Gedaechtnis(tmp_path, uhr, _fasse_wortlaut, auftraege=ordner)
    g.verlauf_loeschen("heute")
    assert gesehen == [True]


# ── SEC-F-49/50/51/52 (Nachtest zu SEC-F-46) ─────────────────────────────────────────────────────────────────────

def test_sec_f_49_gestern_loeschen_wirkt_auch_nach_aufraeumen_ueber_mitternacht(tmp_path):
    o, fake, g, v, uhr = _lauf_mit_geheimnis(tmp_path)
    o.pflege(erzwingen=True)  # Tag D: der Dialog wird zur Zusammenfassung mit dem Inhalt von D
    uhr.vorspulen(86400)
    frage(o, "Wie wird das Wetter?")
    o.pflege(erzwingen=True)  # Tag D+1: die Zusammenfassung trägt weiter den Inhalt von D
    frage(o, "Lösche den Verlauf von gestern")
    frage(o, "Wie ist es morgen?")
    texte = " ".join(n.text for n in fake.anfragen[-1].prompt.nachrichten)
    assert "Kontostand" not in texte and "Sparkasse" not in texte


def test_sec_f_50b_rueckfall_schreibt_nach_dem_loeschen_nichts_mehr(tmp_path):
    from jarvis.core.gedaechtnis import Gedaechtnis
    from jarvis.core.gk_auftrag import Auftragsordner
    from jarvis.core.verlauf import Verlauf
    from tests.hilfen import SimulierteUhr
    from tests.test_dialog import START

    uhr = SimulierteUhr(START)
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    ordner.herzschlag_schreiben()
    g = Gedaechtnis(tmp_path, uhr, _fasse_wortlaut, auftraege=ordner)
    o, *_ = bauen(gueltig("Peinlich."), gueltig("Sonnig."), gedaechtnis=g, verlauf=Verlauf(tmp_path, uhr))
    frage(o, "Mein Kontostand bei der Sparkasse ist peinlich")
    o.pflege(erzwingen=True)
    uhr.vorspulen(3600)
    _, rueckfaelle = ordner.pflege()  # der Kern holt die Liste, noch ohne zu schreiben
    assert rueckfaelle
    frage(o, "Lösche den Verlauf von heute")  # dazwischen: Löschen
    for auftrag in rueckfaelle:
        g._rueckfall(auftrag)
    assert "Kontostand" not in _profil_text(tmp_path) and "Geheimnis" not in _profil_text(tmp_path)
    assert not list(tmp_path.rglob("2026-*.md"))


def test_sec_f_50c_loeschen_und_aufraeumen_schliessen_sich_aus(tmp_path):
    import threading
    import time

    laeuft, weiter = threading.Event(), threading.Event()

    def langsam(text: str) -> str:
        laeuft.set()
        weiter.wait(5)
        return _fasse_wortlaut(text)

    from jarvis.core.verlauf import Verlauf
    from tests.test_gedaechtnis import gd

    g, uhr = gd(tmp_path, langsam)
    o, fake, *_ = bauen(gueltig("Das ist peinlich."), gueltig("Heute ist es sonnig."), gedaechtnis=g,
                        verlauf=Verlauf(tmp_path, uhr))
    frage(o, "Mein Kontostand bei der Sparkasse ist peinlich")
    aufraeumen = threading.Thread(target=lambda: o.pflege(erzwingen=True))
    antwort: list[str] = []
    aufraeumen.start()
    assert laeuft.wait(5)  # die Zusammenfassung läuft
    loeschen = threading.Thread(target=lambda: antwort.extend(frage(o, "Lösche den Verlauf von heute")))
    loeschen.start()
    time.sleep(0.3)
    weiter.set()
    aufraeumen.join(10)
    loeschen.join(10)
    assert antwort and "Verlauf gelöscht" in antwort[0]
    # PO-Entscheidung (Variante 2, DEC-010): Tagesnotiz und Modellkontext sind weg; gemerkte Punkte im Profil
    # bleiben und werden nur mit „Vergiss …“ entfernt – die Antwort sagt das ehrlich.
    assert "Vergiss" in antwort[0] and "Profil" in antwort[0]
    assert "Kontostand" not in v_text(tmp_path)
    frage(o, "Wie wird das Wetter?")
    texte = " ".join(n.text for n in fake.anfragen[-1].prompt.nachrichten)
    assert "Kontostand" not in texte


def v_text(tmp_path) -> str:
    """Tageszusammenfassungen außerhalb des Papierkorbs (dort liegt Gelöschtes 30 Tage, DEC-008)."""
    return "".join(p.read_text(encoding="utf-8") for p in tmp_path.rglob("2026-*.md") if "papierkorb" not in p.parts)


def test_sec_f_51_verwirf_tag_prueft_den_tag_und_folgt_keinem_verlinkten_ordner(tmp_path):
    import pytest

    from jarvis.core.gk_auftrag import Auftragsordner
    from tests.hilfen import SimulierteUhr
    from tests.test_dialog import START

    ordner = Auftragsordner(tmp_path / "gk", SimulierteUhr(START))
    ordner.herzschlag_schreiben()
    fremd = tmp_path / "fremd"
    fremd.mkdir()
    opfer = fremd / "2026-12-17-05.json"
    opfer.write_text("{}", encoding="utf-8")
    for tag in ("../../../fremd/2026-12-17", "*", "2026-12-1?", ""):
        with pytest.raises(ValueError):
            ordner.verwirf_tag(tag)
    assert opfer.exists()
    ordner.zurueckgestellt.parent.mkdir(parents=True, exist_ok=True)
    ordner.zurueckgestellt.symlink_to(fremd, target_is_directory=True)
    assert ordner.verwirf_tag("2026-12-17") == 0
    assert opfer.exists()


def test_sec_f_52_wiederholen_spricht_nach_dem_loeschen_nichts_vom_geloeschten(tmp_path):
    o, fake, g, v, uhr = _lauf_mit_geheimnis(tmp_path)
    frage(o, "Lösche den Verlauf von heute")
    assert "peinlich" not in " ".join(frage(o, "Wiederholen")).lower()
    assert not o._letzte and not o._letzte_tags and o._befehle.letzte_langfassung() is None


def test_antwort_zu_gestern_nennt_die_notiz_von_heute_zu_heute_nicht(tmp_path):
    """K-08 (PO: die Notiz von heute bleibt): Inhalt von gestern kann in ihr stehen, die Antwort sagt es ehrlich."""
    o, fake, g, v, uhr = _lauf_mit_geheimnis(tmp_path)
    o.pflege(erzwingen=True)  # Zusammenfassung des Gesprächs liegt in der Notiz
    uhr.vorspulen(86400)
    gestern = frage(o, "Lösche den Verlauf von gestern")
    assert "Notiz von heute" in gestern[0]
    heute = frage(o, "Lösche den Verlauf von heute")
    assert "Notiz von heute" not in heute[0]
