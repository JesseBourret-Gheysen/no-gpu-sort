from PIL import Image

from no_gpu_sort import media


def test_natural_key_orders_numbers_by_value_and_ignores_case():
    names = ["IMG10.jpg", "img2.jpg", "Img1.jpg", "b.jpg", "a.jpg"]
    assert sorted(names, key=media.natural_key) == [
        "a.jpg", "b.jpg", "Img1.jpg", "img2.jpg", "IMG10.jpg"]


def test_is_image_by_extension_any_case(tmp_path):
    assert media.is_image(tmp_path / "x.HEIC")
    assert media.is_image(tmp_path / "x.webp")
    assert not media.is_image(tmp_path / "x.mp4")
    assert not media.is_image(tmp_path / "x.txt")


def test_metadata_has_file_facts_and_exif(tmp_path):
    path = tmp_path / "photo.jpg"
    exif = Image.Exif()
    exif[0x010F] = "Canon"           # Make
    exif[0x0110] = "EOS R6"          # Model
    exif.get_ifd(0x8769)[0x9003] = "2024:05:01 10:20:30"  # DateTimeOriginal
    Image.new("RGB", (64, 48), "red").save(path, exif=exif)

    meta = dict(media.read_metadata(path))
    assert meta["Name"] == "photo.jpg"
    assert meta["Dimensions"] == "64 × 48"
    assert meta["Format"] == "JPEG"
    assert meta["Make"] == "Canon"
    assert meta["Model"] == "EOS R6"
    assert meta["DateTimeOriginal"] == "2024:05:01 10:20:30"


def test_metadata_of_unreadable_file_still_gives_file_facts(tmp_path):
    path = tmp_path / "broken.jpg"
    path.write_bytes(b"not an image")
    meta = dict(media.read_metadata(path))
    assert meta["Name"] == "broken.jpg"
    assert meta["Size"] == "12 B"
