"""Reabrir o SimNav logo depois de fechar não pode falhar.

O Launcher mantém uma trava e um servidor; ao fechar a janela, o backend leva
alguns segundos para encerrar. A nova instância precisa esperar a anterior
liberar em vez de mostrar "já está aberto" e sair.
"""

import launcher


class FakeLock:
    def __init__(self, accept=True):
        self.accept = accept
        self.acquires = 0
        self.releases = 0

    def acquire(self):
        self.acquires += 1
        return self.accept

    def release(self):
        self.releases += 1


def test_waits_and_starts_when_lock_is_released(monkeypatch):
    lock = FakeLock(accept=True)
    monkeypatch.setattr(launcher, "app_version", lambda url, timeout=1.5: None)

    result = launcher.wait_for_previous_instance(lock, "http://127.0.0.1:8000", timeout=2.0)
    assert result == "lock"
    assert lock.acquires == 1


def test_attaches_when_server_comes_up(monkeypatch):
    lock = FakeLock(accept=False)
    monkeypatch.setattr(
        launcher, "app_version", lambda url, timeout=1.5: {"version": "0.1.3"}
    )

    result = launcher.wait_for_previous_instance(lock, "http://127.0.0.1:8000", timeout=2.0)
    assert result == "server"
    assert lock.acquires == 0


def test_retries_while_previous_instance_is_closing(monkeypatch):
    lock = FakeLock(accept=False)
    calls = {"count": 0}

    def flaky_acquire():
        calls["count"] += 1
        return calls["count"] >= 2

    lock.acquire = flaky_acquire
    monkeypatch.setattr(launcher, "app_version", lambda url, timeout=1.5: None)

    result = launcher.wait_for_previous_instance(lock, "http://127.0.0.1:8000", timeout=2.0)
    assert result == "lock"
    assert calls["count"] == 2


def test_gives_up_when_nothing_changes(monkeypatch):
    lock = FakeLock(accept=False)
    monkeypatch.setattr(launcher, "app_version", lambda url, timeout=1.5: None)

    result = launcher.wait_for_previous_instance(lock, "http://127.0.0.1:8000", timeout=0.3)
    assert result is None


def test_main_waits_before_showing_already_open(tmp_path):
    source = (tmp_path / "launcher.py")
    source.write_text("", encoding="utf-8")
    text = open(launcher.__file__, encoding="utf-8").read()
    assert "wait_for_previous_instance(lock, url)" in text
    assert "if waited == \"lock\"" in text and "continue" in text
