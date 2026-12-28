import json

import pytest

from shortmaker.style import DEFAULTS, asset, assign_colours, load_style, presets
from shortmaker.util import SMError


def write(folder, obj):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "style.json").write_text(json.dumps(obj), encoding="utf-8")


def test_defaults_are_neutral():
    st = load_style()
    assert st["brand"] == "" and st["video"]["res"] == "1080"
    assert set(st["speakers"]) == {"hook", "default"}


def test_layers_short_beats_user_beats_preset(tmp_path):
    write(tmp_path, {"preset": "frovixa", "brand": "Mine"})
    short = tmp_path / "a" / "b"
    short.mkdir(parents=True)
    st = load_style({"video": {"res": "4k"}}, short)
    assert st["brand"] == "Mine"                         # style.json over preset
    assert st["video"]["res"] == "4k"                    # short.json over both
    assert "trevor" in st["speakers"]                    # from the preset


def test_nearest_style_file_wins(tmp_path):
    write(tmp_path, {"brand": "far"})
    write(tmp_path / "x", {"brand": "near"})
    assert load_style(folder=tmp_path / "x")["brand"] == "near"


def test_paths_next_to_style_json_are_found(tmp_path):
    (tmp_path / "like.mov").write_bytes(b"x")
    write(tmp_path, {"cta": {"file": "like.mov"}})
    assert load_style(folder=tmp_path)["cta"]["file"] == str((tmp_path / "like.mov").resolve())


def test_unknown_preset_is_explained():
    with pytest.raises(SMError, match="Available"):
        load_style({"preset": "nope"})


@pytest.mark.parametrize("name", presets())
def test_presets_load_with_their_fonts(name):
    assert all(asset(f).is_file() for f in load_style({"preset": name})["fonts"].values())


def test_new_speakers_get_different_colours_and_defaults_stay_untouched():
    st = assign_colours(DEFAULTS, ["ann", "bob", "ann", "hook"])
    assert st["speakers"]["ann"] != st["speakers"]["bob"]
    assert st["speakers"]["hook"] == DEFAULTS["speakers"]["hook"]
    assert "ann" not in DEFAULTS["speakers"]


def test_empty_palette_keeps_the_default_colour():
    assert "ann" not in assign_colours(load_style({"preset": "frovixa"}), ["ann"])["speakers"]
