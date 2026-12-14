import pytest


@pytest.fixture
def folder(tmp_path):
    """A folder with images, a non-image, a hidden settings-like file and a subfolder."""
    for name in ["img10.jpg", "img2.png", "img1.webp", "notes.txt"]:
        (tmp_path / name).write_bytes(b"x" + name.encode())
    sub = tmp_path / "already-sorted"
    sub.mkdir()
    (sub / "deep.jpg").write_bytes(b"deep")
    return tmp_path
