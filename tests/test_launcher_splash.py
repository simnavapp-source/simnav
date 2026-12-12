import sys
from pathlib import Path

import launcher


class _FakeWindow:
    def __init__(self, intro_done=True):
        self.loaded = []
        self.destroyed = False
        self.intro_done = intro_done
        self.evaluated = []

    def load_url(self, url):
        self.loaded.append(url)

    def destroy(self):
        self.destroyed = True

    def evaluate_js(self, script):
        self.evaluated.append(script)
        return self.intro_done


class _FakeWebview:
    def __init__(self, intro_done=True):
        self.windows = []
        self.created = []
        self.start_func = None
        self.start_kwargs = None
        self.intro_done = intro_done

    def create_window(self, *args, **kwargs):
        window = _FakeWindow(intro_done=self.intro_done)
        self.windows.append(window)
        self.created.append({"args": args, "kwargs": kwargs})
        return window

    def start(self, func=None, **kwargs):
        self.start_func = func
        self.start_kwargs = kwargs
        if func is not None:
            func()


def _install(monkeypatch, fake):
    monkeypatch.setitem(sys.modules, "webview", fake)
    monkeypatch.setattr(launcher, "_configure_webview_environment", lambda: None)


def test_intro_video_starts_before_backend_is_ready(monkeypatch):
    fake = _FakeWebview()
    _install(monkeypatch, fake)
    url = "http://127.0.0.1:8123"
    intro = "file:///C:/SimNav/launch-intro.html"

    reason = launcher._start_window(
        url, debug=False, boot=lambda: True, intro_url=intro
    )

    assert reason == "closed"
    created = fake.created[0]
    # A janela nasce no vídeo, não num splash com a marca.
    assert created["args"][1] == intro
    assert "html" not in created["kwargs"]
    assert fake.start_func is not None
    # Depois do vídeo, o app abre sem repetir a vinheta.
    assert fake.windows[0].loaded == [url + "?intro=played"]
    assert fake.windows[0].destroyed is False
    assert fake.windows[0].evaluated


def test_intro_waits_until_video_finishes(monkeypatch):
    fake = _FakeWebview(intro_done=False)
    _install(monkeypatch, fake)
    monkeypatch.setattr(launcher, "INTRO_MAX_WAIT_MS", 120)

    launcher._start_window(
        "http://127.0.0.1:8123",
        debug=False,
        boot=lambda: True,
        intro_url="file:///C:/SimNav/launch-intro.html",
    )

    # O limite de segurança não pode prender a abertura para sempre.
    assert fake.windows[0].loaded == ["http://127.0.0.1:8123?intro=played"]


def test_intro_page_embeds_the_local_video(monkeypatch, tmp_path):
    video = tmp_path / "_internal" / "simnav" / "static" / "assets" / "intro" / "intro.mp4"
    video.parent.mkdir(parents=True)
    video.write_bytes(b"fake")
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    page = launcher._intro_page(data_dir, tmp_path)

    assert page is not None and page.startswith("file:")
    text = (data_dir / "launch-intro.html").read_text(encoding="utf-8")
    assert video.as_uri() in text
    assert "__VIDEO__" not in text
    assert "SN" not in text.split("<video", 1)[0].replace("SimNav", "")


def test_backend_failure_destroys_intro_window(monkeypatch):
    fake = _FakeWebview()
    _install(monkeypatch, fake)

    launcher._start_window(
        "http://127.0.0.1:8123",
        debug=False,
        boot=lambda: False,
        intro_url="file:///C:/SimNav/launch-intro.html",
    )

    assert fake.windows[0].loaded == []
    assert fake.windows[0].destroyed is True


def test_warm_start_opens_app_directly(monkeypatch):
    fake = _FakeWebview()
    _install(monkeypatch, fake)
    url = "http://127.0.0.1:8123"

    launcher._start_window(url, debug=False, boot=None)

    assert fake.created[0]["args"][1] == url
    assert "html" not in fake.created[0]["kwargs"]
    assert fake.start_func is None
