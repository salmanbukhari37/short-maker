import pytest

from shortmaker import style


@pytest.fixture(autouse=True)
def no_personal_style(monkeypatch, tmp_path):
    """Tests must not pick up a style.json from the developer's own checkout."""
    monkeypatch.delenv("SM_STYLE", raising=False)
    monkeypatch.setattr(style, "ROOT", tmp_path / "no-checkout")
