from pathlib import Path

import pytest

import main as cli
from main import _output_file


def test_output_file_keeps_explicit_file(tmp_path: Path) -> None:
    output = tmp_path / "converted.fit"

    assert _output_file(output, tmp_path / "activity.fit") == output


def test_output_file_accepts_uppercase_fit_suffix(tmp_path: Path) -> None:
    output = tmp_path / "converted.FIT"

    assert _output_file(output, tmp_path / "activity.fit") == output


def test_output_file_uses_existing_directory(tmp_path: Path) -> None:
    output_dir = tmp_path / "existing"
    output_dir.mkdir()

    result = _output_file(output_dir, tmp_path / "25469846446_ACTIVITY.fit")

    assert result == output_dir / "25469846446_ACTIVITY_converted.fit"


def test_output_file_treats_new_suffixless_path_as_directory(tmp_path: Path) -> None:
    output_dir = tmp_path / "new"

    result = _output_file(output_dir, tmp_path / "activity.fit")

    assert result == output_dir / "activity_converted.fit"
    assert not output_dir.exists()


def test_output_file_treats_nested_suffixless_path_as_directory(tmp_path: Path) -> None:
    output_dir = tmp_path / "new" / "nested"

    result = _output_file(output_dir, tmp_path / "activity.fit")

    assert result == output_dir / "activity_converted.fit"


def test_output_file_rejects_other_suffixes(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match=r"--output must be a \.fit file or directory"):
        _output_file(tmp_path / "output.txt", tmp_path / "activity.fit")


def test_main_creates_missing_output_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output_dir = tmp_path / "new" / "nested"
    monkeypatch.setattr(cli, "convert", lambda xlsx, fit: b"converted-fit")

    cli.main(
        [
            str(tmp_path / "export.xlsx"),
            str(tmp_path / "activity.fit"),
            "--output",
            str(output_dir),
        ]
    )

    assert (output_dir / "activity_converted.fit").read_bytes() == b"converted-fit"


def test_main_does_not_create_output_directory_when_conversion_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output_dir = tmp_path / "new"
    monkeypatch.setattr(cli, "convert", lambda xlsx, fit: 1 / 0)

    with pytest.raises(ZeroDivisionError):
        cli.main(
            [
                str(tmp_path / "export.xlsx"),
                str(tmp_path / "activity.fit"),
                "--output",
                str(output_dir),
            ]
        )

    assert not output_dir.exists()
