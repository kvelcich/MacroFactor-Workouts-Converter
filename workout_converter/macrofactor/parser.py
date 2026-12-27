from datetime import date, datetime
from enum import Enum
from pathlib import Path

from openpyxl import load_workbook

from workout_converter.conversion_types import ExerciseSet, Workout

Row = tuple[object, ...]
WORKSHEET_NAME = "Workout Log"


class Column(str, Enum):
    DATE = "Date"
    DURATION = "Workout Duration"
    WORKOUT = "Workout"
    EXERCISE = "Exercise"
    WEIGHT = "Weight (lb)"
    REPS = "Reps"


REQUIRED_COLUMNS = {column.value for column in Column}


def _as_date(value: object) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    return None


def _workout_from_rows(
    rows: list[Row], column_indexes: dict[str, int], workout_date: date
) -> Workout:
    workout_names = {row[column_indexes[Column.WORKOUT]] for row in rows}
    if len(workout_names) > 1:
        raise ValueError(f"Multiple workouts found for {workout_date}")

    workout = Workout(
        name=str(rows[0][column_indexes[Column.WORKOUT]]),
        duration_s=int(rows[0][column_indexes[Column.DURATION]]),
        sets=[],
    )
    for row in rows:
        weight = row[column_indexes[Column.WEIGHT]]
        workout.sets.append(
            ExerciseSet(
                exercise=str(row[column_indexes[Column.EXERCISE]]),
                weight_lb=None if weight in (None, "") else float(weight),
                reps=int(row[column_indexes[Column.REPS]]),
            )
        )
    return workout


def read_workout(xlsx_path: Path, workout_date: date) -> Workout:
    workbook = load_workbook(xlsx_path, read_only=True, data_only=True)
    try:
        if WORKSHEET_NAME not in workbook.sheetnames:
            raise ValueError(f"Workbook has no '{WORKSHEET_NAME}' sheet")
        rows = workbook[WORKSHEET_NAME].iter_rows(values_only=True)
        header = next(rows, None)
        if header is None:
            raise ValueError("'Workout Log' sheet is empty")
        column_indexes = {name: index for index, name in enumerate(header) if name}
        if missing := REQUIRED_COLUMNS - column_indexes.keys():
            raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

        rows_for_date = [
            row
            for row in rows
            if any(value is not None for value in row)
            and _as_date(row[column_indexes[Column.DATE]]) == workout_date
        ]
        if not rows_for_date:
            raise ValueError(f"No workout found for {workout_date}")

        return _workout_from_rows(rows_for_date, column_indexes, workout_date)
    finally:
        workbook.close()
