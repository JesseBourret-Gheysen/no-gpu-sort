from no_gpu_sort.core import SortSession
from no_gpu_sort import settings


def names(session):
    return [p.name for p in session.images]


def test_lists_only_top_level_images_in_natural_order(folder):
    s = SortSession(folder)
    assert names(s) == ["img1.webp", "img2.png", "img10.jpg"]
    assert s.current.name == "img1.webp"
    assert (s.index, s.count) == (0, 3)


def test_opening_on_an_image_starts_at_that_image(folder):
    s = SortSession(folder, start_at="img2.png")
    assert s.current.name == "img2.png"


def test_navigation_stops_at_both_ends(folder):
    s = SortSession(folder)
    s.prev()
    assert s.index == 0
    s.last()
    s.next()
    assert s.current.name == "img10.jpg"
    s.first()
    s.next()
    assert s.current.name == "img2.png"


def test_new_folder_needs_setup_until_bindings_are_given(folder):
    s = SortSession(folder)
    assert s.needs_setup
    s.set_bindings({"Left": "keep"})
    assert not s.needs_setup
    assert settings.load(folder).bindings == {"Left": "keep"}


def test_reopening_reuses_bindings_and_resumes_at_last_image(folder):
    s = SortSession(folder)
    s.set_bindings({"Left": "keep"})
    s.next()
    s.close()
    again = SortSession(folder)
    assert not again.needs_setup
    assert again.bindings == {"Left": "keep"}
    assert again.current.name == "img2.png"


def test_explicit_start_image_beats_remembered_position(folder):
    s = SortSession(folder)
    s.set_bindings({"Left": "keep"})
    s.last()
    s.close()
    assert SortSession(folder, start_at="img1.webp").current.name == "img1.webp"


def test_sort_key_moves_current_image_into_its_folder_creating_it(folder):
    s = SortSession(folder)
    s.set_bindings({"Left": "keep", "Right": "toss"})
    moved = s.sort("Left")
    assert moved == folder / "keep" / "img1.webp"
    assert moved.read_bytes() == b"ximg1.webp"
    assert not (folder / "img1.webp").exists()
    assert names(s) == ["img2.png", "img10.jpg"]
    assert s.current.name == "img2.png"


def test_sorting_the_last_image_shows_the_one_before(folder):
    s = SortSession(folder, start_at="img10.jpg")
    s.set_bindings({"Left": "keep"})
    s.sort("Left")
    assert s.current.name == "img2.png"


def test_name_clash_in_target_folder_gets_numbered_suffix(folder):
    (folder / "keep").mkdir()
    (folder / "keep" / "img1.webp").write_bytes(b"old")
    (folder / "keep" / "img1 (1).webp").write_bytes(b"older")
    s = SortSession(folder)
    s.set_bindings({"Left": "keep"})
    assert s.sort("Left") == folder / "keep" / "img1 (2).webp"
    assert (folder / "keep" / "img1.webp").read_bytes() == b"old"


def test_absolute_folder_path_is_used_as_is(folder, tmp_path_factory):
    elsewhere = tmp_path_factory.mktemp("other-drive") / "picked"
    s = SortSession(folder)
    s.set_bindings({"a": str(elsewhere)})
    assert s.sort("a") == elsewhere / "img1.webp"


def test_unbound_key_does_nothing(folder):
    s = SortSession(folder)
    s.set_bindings({"Left": "keep"})
    assert s.sort("w") is None
    assert s.count == 3


def test_image_removed_outside_the_app_is_skipped_not_an_error(folder):
    s = SortSession(folder)
    s.set_bindings({"Left": "keep"})
    (folder / "img1.webp").unlink()
    assert s.sort("Left") is None
    assert names(s) == ["img2.png", "img10.jpg"]
    assert not (folder / "keep").exists()


def test_confirmed_delete_moves_image_into_delete_me_folder(folder):
    s = SortSession(folder)
    s.set_bindings({"Left": "keep"})
    assert s.delete() == folder / "delete-me" / "img1.webp"
    assert names(s) == ["img2.png", "img10.jpg"]


def test_undo_puts_a_sorted_image_back_and_shows_it(folder):
    s = SortSession(folder, start_at="img2.png")
    s.set_bindings({"Left": "keep"})
    s.sort("Left")
    assert s.undo() == folder / "img2.png"
    assert (folder / "img2.png").read_bytes() == b"ximg2.png"
    assert not (folder / "keep" / "img2.png").exists()
    assert names(s) == ["img1.webp", "img2.png", "img10.jpg"]
    assert s.current.name == "img2.png"


def test_undo_walks_back_through_several_actions(folder):
    s = SortSession(folder)
    s.set_bindings({"Left": "keep"})
    s.sort("Left")
    s.delete()
    s.undo()
    s.undo()
    assert names(s) == ["img1.webp", "img2.png", "img10.jpg"]
    assert s.undo() is None


def test_undo_does_not_overwrite_a_file_that_took_the_old_name(folder):
    s = SortSession(folder)
    s.set_bindings({"Left": "keep"})
    s.delete()
    (folder / "img1.webp").write_bytes(b"newcomer")
    assert s.undo() == folder / "img1 (1).webp"
    assert (folder / "img1.webp").read_bytes() == b"newcomer"


def test_delete_me_folder_cannot_be_a_sort_folder(folder):
    import pytest
    s = SortSession(folder)
    with pytest.raises(ValueError):
        s.set_bindings({"Left": "delete-me"})


def test_bindings_only_accept_the_eight_sort_keys(folder):
    import pytest
    s = SortSession(folder)
    with pytest.raises(ValueError):
        s.set_bindings({"q": "keep"})


def test_two_keys_cannot_share_a_folder(folder):
    import pytest
    s = SortSession(folder)
    with pytest.raises(ValueError):
        s.set_bindings({"Left": "keep", "Right": "keep/"})


def test_existing_subfolders_are_offered_as_folder_suggestions(folder):
    (folder / "delete-me").mkdir()
    (folder / ".hidden").mkdir()
    (folder / "Beta").mkdir()
    assert SortSession(folder).suggested_folders() == ["already-sorted", "Beta"]


def test_gallery_folder_itself_cannot_be_a_sort_folder(folder):
    import pytest
    s = SortSession(folder)
    with pytest.raises(ValueError):
        s.set_bindings({"Left": "."})
    with pytest.raises(ValueError):
        s.set_bindings({"Left": str(folder)})
