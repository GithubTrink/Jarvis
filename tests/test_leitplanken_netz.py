"""Netzsperre um DNS und UDP erweitert (TASK-037).

Traceability: TASK-037 (Kritiker F-04, Security N-3).
Kein Test schickt etwas über das Netz: ohne Sperre gehen UDP-Pakete nur an 127.0.0.1 (Port 9, discard).
"""

from __future__ import annotations

import socket

import pytest

from tests.leitplanken import NetzGesperrtFehler

# --- AK1: DNS über getaddrinfo ------------------------------------------------------


@pytest.mark.parametrize("name", ["example.com", b"example.com", "api.anthropic.com"])
def test_getaddrinfo_fremder_name_wirft(name):
    with pytest.raises(NetzGesperrtFehler):
        socket.getaddrinfo(name, 80)


def test_getaddrinfo_meldung_nennt_namen():
    with pytest.raises(NetzGesperrtFehler) as ei:
        socket.getaddrinfo("example.com", 443, type=socket.SOCK_STREAM)
    assert "example.com" in str(ei.value)


@pytest.mark.parametrize("name", ["localhost", "LOCALHOST", None, "127.0.0.1", "::1"])
def test_getaddrinfo_localhost_und_adressen_erlaubt(name):
    assert socket.getaddrinfo(name, 80, type=socket.SOCK_STREAM)


@pytest.mark.parametrize("funktion", ["gethostbyname", "gethostbyname_ex"])
def test_gethostbyname_fremder_name_wirft(funktion):
    with pytest.raises(NetzGesperrtFehler):
        getattr(socket, funktion)("example.com")


def test_gethostbyname_localhost_erlaubt():
    assert socket.gethostbyname("localhost").startswith("127.")


# --- AK2: UDP sendto/sendmsg -----------------------------------------------------------


def test_udp_sendto_loopback_wirft():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s, pytest.raises(NetzGesperrtFehler):
        s.sendto(b"x", ("127.0.0.1", 9))


def test_udp_sendto_mit_flags_wirft():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s, pytest.raises(NetzGesperrtFehler):
        s.sendto(b"x", 0, ("127.0.0.1", 9))


def test_udp_sendmsg_wirft():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s, pytest.raises(NetzGesperrtFehler):
        s.sendmsg([b"x"], [], 0, ("127.0.0.1", 9))


def test_udp_sendto_ipv6_wirft():
    try:
        s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    except OSError:
        pytest.skip("IPv6 nicht verfügbar")
    with s, pytest.raises(NetzGesperrtFehler):
        s.sendto(b"x", ("::1", 9))


def test_af_unix_datagramm_bleibt_erlaubt(tmp_path):
    pfad = str(tmp_path / "d.sock")
    empfaenger = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    try:
        empfaenger.bind(pfad)
        sender.sendto(b"ping", pfad)
        sender.sendmsg([b"pong"], [], 0, pfad)
        assert empfaenger.recv(4) == b"ping"
        assert empfaenger.recv(4) == b"pong"
    finally:
        sender.close()
        empfaenger.close()


# --- Marker netz hebt auch die neuen Sperren auf ---------------------------------------


@pytest.mark.netz
def test_netz_marker_hebt_dns_und_udp_sperre_auf():
    assert socket.getaddrinfo("localhost", 80)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        assert s.sendto(b"x", ("127.0.0.1", 9)) == 1  # nur Loopback, Port 9 (discard)


def test_dns_sperre_gilt_wieder_nach_marker_test():
    with pytest.raises(NetzGesperrtFehler):
        socket.getaddrinfo("example.com", 80)
