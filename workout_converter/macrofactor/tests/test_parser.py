from datetime import date
from pathlib import Path

import pytest
from openpyxl import Workbook

from workout_converter.conversion_types import ExerciseSet, Workout
from workout_converter.macrofactor.parser import WORKSHEET_NAME, read_workout

EXPORT_PATH = Path(__file__).parents[2] / "tests" / "fixtures" / "macrofactor.xlsx"
HEADER = [
    "Date",
    "Workout Duration",
    "Workout",
    "Exercise",
    "Weight (lb)",
    "Reps",
]


def _write_workbook(path: Path, rows: list[tuple[object, ...]]) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = WORKSHEET_NAME
    sheet.append(HEADER)
    for row in rows:
        sheet.append(row)
    workbook.save(path)
    workbook.close()
    return path


def test_read_workout_reads_real_export_layout() -> None:
    workout = read_workout(EXPORT_PATH, date(2026, 12, 15))

    assert workout == Workout(
        name="Pull A",
        duration_s=1800,
        sets=[
            ExerciseSet(exercise="Cable Row", weight_lb=30.0, reps=8),
            ExerciseSet(exercise="Cable Row", weight_lb=40.0, reps=9),
            ExerciseSet(exercise="Single Arm Curl", weight_lb=5.0, reps=12),
            ExerciseSet(exercise="Single Arm Curl", weight_lb=6.0, reps=11),
            ExerciseSet(exercise="Single Arm Curl", weight_lb=8.0, reps=9),
            ExerciseSet(exercise="Push-Up", weight_lb=None, reps=14),
        ],
    )


def test_read_workout_rejects_missing_date() -> None:
    with pytest.raises(ValueError, match="No workout found for 2026-12-19"):
        read_workout(EXPORT_PATH, date(2026, 12, 19))


def test_read_workout_rejects_multiple_workouts_on_one_date() -> None:
    with pytest.raises(ValueError, match="Multiple workouts found for 2026-12-17"):
        read_workout(EXPORT_PATH, date(2026, 12, 17))


def test_read_workout_ignores_cardio_rows(tmp_path: Path) -> None:
    path = _write_workbook(
        tmp_path / "export.xlsx",
        [
            ("2026-12-18", 1200, "Mixed", "Treadmill Run", None, None),
            ("2026-12-18", 1200, "Mixed", "Push-Up", None, 10),
        ],
    )

    workout = read_workout(path, date(2026, 12, 18))

    assert workout == Workout(
        name="Mixed",
        duration_s=1200,
        sets=[ExerciseSet(exercise="Push-Up", weight_lb=None, reps=10)],
    )


def test_read_workout_ignores_unparseable_dates_on_other_rows(
    tmp_path: Path,
) -> None:
    path = _write_workbook(
        tmp_path / "export.xlsx",
        [
            ("12/15/2026", 1200, "Old", "Cable Row", 30, 8),
            ("2026-12-18", 1200, "Current", "Push-Up", None, 10),
        ],
    )

    workout = read_workout(path, date(2026, 12, 18))

    assert workout.name == "Current"
    assert workout.sets == [ExerciseSet(exercise="Push-Up", weight_lb=None, reps=10)]


def test_read_workout_rejects_date_with_only_cardio(tmp_path: Path) -> None:
    path = _write_workbook(
        tmp_path / "export.xlsx",
        [("2026-12-18", 1200, "Run", "Treadmill Run", None, None)],
    )

    with pytest.raises(ValueError, match="No strength sets found for 2026-12-18"):
        read_workout(path, date(2026, 12, 18))


def test_read_workout_ignores_partial_non_strength_rows(tmp_path: Path) -> None:
    path = _write_workbook(
        tmp_path / "export.xlsx",
        [
            ("2026-12-18", None, None, None, None, None),
            ("2026-12-18", 1200, "Strength", "Push-Up", None, 10),
        ],
    )

    workout = read_workout(path, date(2026, 12, 18))

    assert workout.name == "Strength"
    assert len(workout.sets) == 1


@pytest.mark.parametrize(
    ("row", "error"),
    [
        (
            ("2026-12-18", 1200, None, "Push-Up", None, 10),
            "Row 2: missing workout name",
        ),
        (
            ("2026-12-18", None, "Strength", "Push-Up", None, 10),
            "Row 2: missing workout duration",
        ),
    ],
)
def test_read_workout_reports_missing_strength_metadata(
    tmp_path: Path, row: tuple[object, ...], error: str
) -> None:
    path = _write_workbook(tmp_path / "export.xlsx", [row])

    with pytest.raises(ValueError, match=error):
        read_workout(path, date(2026, 12, 18))


@pytest.mark.parametrize(
    ("row", "error"),
    [
        (
            ("2026-12-18", 1200, "Strength", 123, None, 10),
            "Row 2: invalid 'Exercise'",
        ),
        (
            ("2026-12-18", 1200, "Strength", "Push-Up", None, "ten"),
            "Row 2: invalid 'Reps'",
        ),
    ],
)
def test_read_workout_rejects_invalid_strength_cells(
    tmp_path: Path, row: tuple[object, ...], error: str
) -> None:
    path = _write_workbook(tmp_path / "export.xlsx", [row])

    with pytest.raises(ValueError, match=error):
        read_workout(path, date(2026, 12, 18))
