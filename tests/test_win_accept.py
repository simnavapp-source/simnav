import sys

import pytest

from simnav import win_accept

pytestmark = pytest.mark.skipif(
    sys.platform != "win32", reason="correção específica do Proactor no Windows"
)


class FakeSock:
    def __init__(self, fd=5):
        self.fd = fd
        self.closed = False

    def fileno(self):
        return -1 if self.closed else self.fd

    def getsockname(self):
        return ("127.0.0.1", 8000)

    def setsockopt(self, *args):
        pass

    def close(self):
        self.closed = True


class FakeFuture:
    def __init__(self, result=None, error=None):
        self._result = result
        self._error = error
        self.callbacks = []

    def result(self):
        if self._error is not None:
            raise self._error
        return self._result

    def add_done_callback(self, callback):
        self.callbacks.append(callback)


class FakeProactor:
    def __init__(self, failures=0):
        self.calls = 0
        self.failures = failures
        self.listeners = []

    def accept(self, sock):
        self.calls += 1
        self.listeners.append(sock)
        if self.calls <= self.failures:
            return FakeFuture(error=OSError(64, "nome da rede indisponível"))
        return FakeFuture(result=(object(), ("127.0.0.1", 4242)))


class FakeLoop:
    _debug = False

    def __init__(self, proactor):
        self._proactor = proactor
        self._accept_futures = {}
        self.soon = []
        self.later = []
        self.transports = []
        self._closed = False

    def call_soon(self, callback, *args):
        self.soon.append((callback, args))

    def call_later(self, delay, callback, *args):
        self.later.append((delay, callback, args))

    def is_closed(self):
        return self._closed

    def call_exception_handler(self, context):
        raise AssertionError(f"erro fatal inesperado: {context}")

    def _make_socket_transport(self, conn, protocol, extra=None, server=None):
        self.transports.append((conn, extra))

    def _make_ssl_transport(self, *args, **kwargs):
        raise AssertionError("SSL não deveria ser usado neste teste")


def _drive(loop, queue):
    assert queue, "uma continuação do accept deveria ter sido agendada"
    callback, args = queue.pop(0)
    callback(*args)


def _complete(loop, sock):
    """Conclui o accept pendente, disparando o callback como o asyncio faria."""
    future = loop._accept_futures[sock.fileno()]
    callbacks = list(future.callbacks)
    future.callbacks.clear()
    for callback in callbacks:
        callback(future)


def test_accept_failure_rebinds_listener_and_keeps_serving(monkeypatch):
    old = FakeSock()
    new = FakeSock(fd=6)
    proactor = FakeProactor(failures=1)
    loop = FakeLoop(proactor)
    monkeypatch.setattr(win_accept, "_rebind", lambda *args, **kwargs: new)

    win_accept._start_serving(loop, lambda: object(), old)
    _drive(loop, loop.soon)  # começa o accept
    _complete(loop, old)  # AcceptEx falha

    assert old.closed
    assert not new.closed
    assert loop.soon, "o accept no listener recriado deveria ser imediato"

    _drive(loop, loop.soon)
    assert proactor.calls == 2
    assert proactor.listeners[-1] is new, "deve aceitar no listener recriado"


def test_failed_rebind_keeps_retrying_with_backoff(monkeypatch):
    old = FakeSock()
    proactor = FakeProactor(failures=1)
    loop = FakeLoop(proactor)
    monkeypatch.setattr(win_accept, "_rebind", lambda *args, **kwargs: None)

    win_accept._start_serving(loop, lambda: object(), old)
    _drive(loop, loop.soon)
    _complete(loop, old)

    assert old.closed
    assert proactor.calls == 1
    assert len(loop.later) == 1
    delay, callback, args = loop.later.pop(0)
    assert 0 < delay <= 0.5

    callback(*args)  # tenta reabrir de novo, sem tocar no socket quebrado
    assert proactor.calls == 1
    assert len(loop.later) == 1
    assert loop.later[0][0] <= 0.5


def test_closed_loop_stops_without_touching_the_socket():
    proactor = FakeProactor()
    loop = FakeLoop(proactor)
    sock = FakeSock()

    win_accept._start_serving(loop, lambda: object(), sock)
    loop._closed = True
    _drive(loop, loop.soon)

    assert proactor.calls == 0
    assert not sock.closed
    assert not loop.later


def test_install_replaces_proactor_hooks_once():
    from asyncio import windows_events

    win_accept._installed = False
    win_accept.install()

    assert windows_events.ProactorEventLoop._start_serving is win_accept._start_serving
    assert windows_events.IocpProactor.accept is win_accept._accept

    patched = windows_events.ProactorEventLoop._start_serving
    win_accept.install()
    assert windows_events.ProactorEventLoop._start_serving is patched
