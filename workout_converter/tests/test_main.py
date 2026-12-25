from pathlib import Path

from main import _output_file


def test_output_file_keeps_explicit_file(tmp_path: Path) -> None:
    output = tmp_path / "converted.fit"

    assert _output_file(output, tmp_path / "activity.fit") == output


def test_output_file_uses_directory_and_garmin_stem(tmp_path: Path) -> None:
    output_dir = tmp_path / "output"
    output_dir.mkdir()

    result = _output_file(output_dir, tmp_path / "activity.fit")

    assert result == output_dir / "activity_converted.fit"


def test_output_file_uses_existing_directory(tmp_path: Path) -> None:
    output_dir = tmp_path / "existing"
    output_dir.mkdir()

    result = _output_file(output_dir, tmp_path / "25469846446_ACTIVITY.fit")

    assert result == output_dir / "25469846446_ACTIVITY_converted.fit"
