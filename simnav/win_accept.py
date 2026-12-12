"""Accept tolerante a falhas do ProactorEventLoop no Windows.

O Chromium (WebView2) abre conexões especulativas e, sob carga, o ``AcceptEx``
falha com ``WinError 64`` (ERROR_NETNAME_DELETED). O asyncio trata qualquer
``OSError`` do accept como fatal: registra "Accept failed on a socket" e fecha o
socket de escuta; o app instalado parece travado (a porta 8000 some do
``netstat``). Pior: nesse estado o próprio socket de escuta deixa de aceitar —
repetir o ``AcceptEx`` devolve o mesmo erro para sempre.

A recuperação aqui é descartar o listener quebrado e abrir outro no mesmo
endereço. Novas conexões voltam em poucos milissegundos, sem reiniciar o
processo nem perder licença/estado.
"""

from __future__ import annotations

import asyncio
import logging
import socket
import struct
import sys

_installed = False

# Só para deixar o log compreensível: qualquer OSError no accept é tratado como
# falha do listener, porque fechar a porta nunca é a recuperação desejada para um
# serviço local.
_log = logging.getLogger("uvicorn.error")


def install() -> None:
    """Aplica a correção uma única vez (e somente no Windows)."""
    global _installed
    if _installed or sys.platform != "win32":
        return
    _installed = True

    from asyncio import windows_events

    if hasattr(windows_events.ProactorEventLoop, "_start_serving"):
        windows_events.ProactorEventLoop._start_serving = _start_serving
    if hasattr(windows_events.IocpProactor, "accept"):
        windows_events.IocpProactor.accept = _accept


def _accept(self, listener):
    """Cópia de ``IocpProactor.accept`` que fecha o socket em qualquer falha.

    A implementação original só fecha a conexão em ``CancelledError``; nos
    erros do ``AcceptEx`` o socket ficaria pendurado até o GC.
    """
    from asyncio import windows_events as we

    self._register_with_iocp(listener)
    conn = self._get_accept_socket(listener.family)
    ov = we._overlapped.Overlapped(we.NULL)
    ov.AcceptEx(listener.fileno(), conn.fileno())

    def finish_accept(trans, key, ov):
        ov.getresult()
        # Use SO_UPDATE_ACCEPT_CONTEXT so getsockname() etc work.
        buf = struct.pack("@P", listener.fileno())
        conn.setsockopt(
            socket.SOL_SOCKET, we._overlapped.SO_UPDATE_ACCEPT_CONTEXT, buf
        )
        conn.settimeout(listener.gettimeout())
        return conn, conn.getpeername()

    future = self._register(ov, listener, finish_accept)

    def cleanup(done):
        failed = True
        if not done.cancelled():
            try:
                failed = done.exception() is not None
            except Exception:  # noqa: BLE001 - cancelamento/erro já tratado
                failed = True
        if failed:
            conn.close()

    future.add_done_callback(cleanup)
    return future


def _rebind(
    address, family: int, proto: int, backlog: int, v6only: int | None
) -> socket.socket | None:
    """Abre um novo socket de escuta no endereço informado."""
    new = None
    try:
        new = socket.socket(family, socket.SOCK_STREAM, proto)
        new.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if family == socket.AF_INET6 and v6only is not None:
            try:
                new.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, v6only)
            except OSError:
                pass
        new.bind(address)
        new.listen(backlog)
        new.setblocking(False)
        return new
    except OSError:
        if new is not None:
            try:
                new.close()
            except OSError:
                pass
        return None


def _swap_server_socket(server, old: socket.socket, new: socket.socket) -> None:
    """Atualiza a lista interna do asyncio.Server para o socket recriado."""
    sockets = getattr(server, "_sockets", None)
    if not sockets:
        return
    try:
        server._sockets = [new if item is old else item for item in sockets]
    except Exception:  # noqa: BLE001 - implementação interna pode mudar
        pass


def _start_serving(
    self,
    protocol_factory,
    sock,
    sslcontext=None,
    server=None,
    backlog=100,
    ssl_handshake_timeout=None,
    ssl_shutdown_timeout=None,
):
    """Substitui ``ProactorEventLoop._start_serving`` mantendo a porta viva."""
    try:
        # Permite abrir o substituto enquanto o listener atual ainda está de pé
        # (troca sem janela em que a porta fica recusando conexões).
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 0)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    except OSError:
        pass
    try:
        address = sock.getsockname()
    except (OSError, AttributeError):
        address = None
    family = getattr(sock, "family", socket.AF_INET)
    proto = getattr(sock, "proto", 0)
    v6only = None
    if family == socket.AF_INET6:
        try:
            v6only = sock.getsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY)
        except OSError:
            v6only = None

    state = {
        "sock": sock,
        # Socket que está na lista de sockets do asyncio.Server.
        "registered": sock,
        "failures": 0,
    }

    def open_listener():
        if address is None:
            return None
        return _rebind(address, family, proto, backlog, v6only)

    def loop(f=None):
        current = state["sock"]
        try:
            if f is not None:
                conn, addr = f.result()
                state["failures"] = 0
                if self._debug:
                    _log.debug("%r got a new connection from %r: %r", server, addr, conn)
                protocol = protocol_factory()
                if sslcontext is not None:
                    self._make_ssl_transport(
                        conn,
                        protocol,
                        sslcontext,
                        server_side=True,
                        extra={"peername": addr},
                        server=server,
                        ssl_handshake_timeout=ssl_handshake_timeout,
                        ssl_shutdown_timeout=ssl_shutdown_timeout,
                    )
                else:
                    self._make_socket_transport(
                        conn, protocol, extra={"peername": addr}, server=server
                    )
            if self.is_closed():
                return
            if current is None or current.fileno() == -1:
                current = open_listener()
                if current is None:
                    raise OSError(0, "listener indisponível")
                state["sock"] = current
                _swap_server_socket(server, state["registered"], current)
                state["registered"] = current
            f = self._proactor.accept(current)
        except OSError as exc:
            if self.is_closed():
                return
            state["failures"] += 1
            broken = state["sock"]
            # Abre o substituto ANTES de fechar o listener quebrado: a porta não
            # fica recusando conexões entre um e outro.
            replacement = open_listener()
            if broken is not None:
                self._accept_futures.pop(broken.fileno(), None)
                try:
                    broken.close()
                except OSError:
                    pass
            state["sock"] = replacement
            if replacement is not None:
                _log.warning("Accept falhou (%s); porta de escuta recriada", exc)
                _swap_server_socket(server, state["registered"], replacement)
                state["registered"] = replacement
                state["failures"] = 0
                self.call_soon(loop)
                return
            if state["failures"] == 1 or state["failures"] % 25 == 0:
                _log.warning(
                    "Accept falhou (%s); recriando a porta de escuta", exc
                )
            delay = min(0.005 * (2 ** min(state["failures"] - 1, 7)), 0.5)
            self.call_later(delay, loop)
        except asyncio.CancelledError:
            if current is not None:
                current.close()
        else:
            self._accept_futures[current.fileno()] = f
            f.add_done_callback(loop)

    self.call_soon(loop)
