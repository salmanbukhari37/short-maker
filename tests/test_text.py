from shortmaker import captions
from shortmaker.spec import parse_voice_name
from shortmaker.style import load_style


def test_explicit_and_automatic_caption_splits():
    assert captions.split_chunks("one | two", 6) == ["one", "two"]
    parts = captions.split_chunks("this is a long line that has far too many words in it", 6)
    assert len(parts) > 1 and all(captions.word_count(p) <= 6 for p in parts)


def test_emoji_is_drawn_in_colour():
    im = captions.emoji_img("\U0001F480", 60, load_style()["fonts"]["emoji"])
    assert im is not None and im.height == 60


def test_voice_file_names():
    st = load_style()
    assert parse_voice_name("sam__hello-there", st)[0::2] == ("sam", "hello there")
    who, tags, hint, _ = parse_voice_name("Sam-Miller-2026-01-02-03-04-[proud]-I-did-it", st)
    assert (who, tags, hint) == ("sam", "proud", "I did it")
    assert parse_voice_name("take 1", st)[0] is None


def test_frovixa_preset_ignores_the_game_tag():
    st = load_style({"preset": "frovixa"})
    assert parse_voice_name("(GTA-V)-Trevor-Philips-2026-01-02-03-04-hi", st)[0] == "trevor"
