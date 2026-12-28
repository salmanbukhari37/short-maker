import json
import sys

import pytest

from shortmaker import cli
from shortmaker.util import probe


def run(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["shortmaker", *map(str, args)])
    cli.main()


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    from shortmaker.demo import make_demo
    return make_demo(tmp_path_factory.mktemp("shorts") / "my demo's folder")


def test_scan_preview_render_thumb(demo, monkeypatch, capsys):
    run(monkeypatch, "scan", demo)
    run(monkeypatch, "preview", demo)
    run(monkeypatch, "render", demo, "--codec", "x264")
    run(monkeypatch, "thumb", demo)
    out = capsys.readouterr().out
    assert "WARNING" not in out and "CHECK" not in out
    info = probe(demo / "Demo_FINAL_1080.mp4")
    assert (info["width"], info["height"], info["has_audio"]) == (1080, 1920, True)
    assert abs(info["duration"] - 8.5) < 0.15
    assert (demo / "Demo_thumbnail.jpg").stat().st_size > 10000
    assert "One JSON file in" in (demo / "Demo_captions.srt").read_text(encoding="utf-8")


def test_a_second_render_reuses_finished_chunks(demo, monkeypatch, capsys):
    run(monkeypatch, "render", demo, "--codec", "x264")
    capsys.readouterr()
    run(monkeypatch, "render", demo, "--codec", "x264")
    assert "chunk 1/" not in capsys.readouterr().out


def test_mistakes_in_short_json_are_explained(demo, tmp_path, monkeypatch, capsys):
    spec = json.loads((demo / "short.json").read_text(encoding="utf-8"))
    spec["clips"]["a"] = str(demo / "clip.mp4")
    spec["lines"] = []
    spec["tmeline"] = []
    (tmp_path / "short.json").write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        run(monkeypatch, "preview", tmp_path)
    assert e.value.code == 2 and "tmeline" in capsys.readouterr().out


def test_init_never_overwrites(tmp_path, monkeypatch, capsys):
    run(monkeypatch, "init", tmp_path, "--brand", "Mine")
    before = (tmp_path / "style.json").read_text(encoding="utf-8")
    with pytest.raises(SystemExit):
        run(monkeypatch, "init", tmp_path, "--brand", "Other")
    assert (tmp_path / "style.json").read_text(encoding="utf-8") == before


def test_demo_refuses_a_folder_with_files(demo, monkeypatch, capsys):
    with pytest.raises(SystemExit):
        run(monkeypatch, "demo", demo)
