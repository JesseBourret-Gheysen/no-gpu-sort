from no_gpu_sort import settings


def test_folder_without_settings_file_needs_setup(tmp_path):
    assert settings.load(tmp_path) is None


def test_bindings_and_last_image_round_trip(tmp_path):
    s = settings.Settings(bindings={"Left": "cats", "Right": "dogs"}, last_image="b.jpg")
    settings.save(tmp_path, s)
    assert settings.load(tmp_path) == s


def test_corrupt_settings_file_is_treated_as_new_folder(tmp_path):
    (tmp_path / settings.FILENAME).write_text("{not json")
    assert settings.load(tmp_path) is None


def test_folders_are_bound_to_keys_in_arrow_then_adsw_order():
    assert settings.bindings_for(["a1", "b2", "c3", "d4", "e5"]) == {
        "Left": "a1", "Right": "b2", "Up": "c3", "Down": "d4", "a": "e5"}


def test_more_than_eight_folders_is_rejected():
    import pytest
    with pytest.raises(ValueError):
        settings.bindings_for([str(i) for i in range(9)])
