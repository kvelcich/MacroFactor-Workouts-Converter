from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path

from openpyxl import load_workbook
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from workout_converter.conversion_types import ExerciseSet, Workout

WORKSHEET_NAME = "Workout Log"
DATA_START_ROW = 2
CellValue = str | int | float | bool | date | datetime | time | timedelta | None
Row = tuple[CellValue, ...]


class _Columns:
    DATE = "Date"
    DURATION = "Workout Duration"
    WORKOUT = "Workout"
    EXERCISE = "Exercise"
    WEIGHT = "Weight (lb)"
    REPS = "Reps"


class _WorkbookRow(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True, str_strip_whitespace=True)

    workout_date: date | None = Field(alias=_Columns.DATE)
    duration_s: int | None = Field(alias=_Columns.DURATION)
    workout: str | None = Field(alias=_Columns.WORKOUT)
    exercise: str | None = Field(alias=_Columns.EXERCISE)
    weight_lb: float | None = Field(alias=_Columns.WEIGHT)
    reps: int | None = Field(alias=_Columns.REPS)

    @field_validator("*", mode="before")
    @classmethod
    def blank_cell_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value


@dataclass(frozen=True)
class _NumberedRow:
    number: int
    cells: _WorkbookRow


REQUIRED_COLUMNS = {
    field.alias
    for field in _WorkbookRow.model_fields.values()
    if field.alias is not None
}


def _as_date(value: CellValue) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None
    return None


def _row_error(row_number: int, error: ValidationError) -> ValueError:
    detail = next(iter(error.errors(include_url=False, include_input=False)))
    (field,) = detail["loc"]
    return ValueError(f"Row {row_number}: invalid {field!r}: {detail['msg']}")


def _matching_rows(
    rows: Iterator[Row],
    header: Row,
    workout_date: date,
) -> list[_NumberedRow]:
    matched_rows: list[_NumberedRow] = []
    for row_number, row in enumerate(rows, start=DATA_START_ROW):
        if all(value is None for value in row):
            continue
        row_data = {
            name: value for name, value in zip(header, row) if isinstance(name, str)
        }
        if _as_date(row_data.get(_Columns.DATE)) != workout_date:
            continue
        try:
            cells = _WorkbookRow.model_validate(row_data)
        except ValidationError as error:
            raise _row_error(row_number, error) from error
        matched_rows.append(_NumberedRow(row_number, cells))
    return matched_rows


def _workout_from_rows(rows: list[_NumberedRow], workout_date: date) -> Workout:
    strength_rows = [
        row
        for row in rows
        if row.cells.exercise is not None and row.cells.reps is not None
    ]
    if not strength_rows:
        raise ValueError(f"No strength sets found for {workout_date}")

    workout_names: set[str] = set()
    for numbered_row in strength_rows:
        cells = numbered_row.cells
        if cells.workout is None:
            raise ValueError(f"Row {numbered_row.number}: missing workout name")
        if cells.duration_s is None:
            raise ValueError(f"Row {numbered_row.number}: missing workout duration")
        workout_names.add(cells.workout)
    if len(workout_names) > 1:
        raise ValueError(f"Multiple workouts found for {workout_date}")

    first_cells = strength_rows[0].cells
    assert first_cells.workout is not None
    assert first_cells.duration_s is not None
    workout = Workout(
        name=first_cells.workout,
        duration_s=first_cells.duration_s,
        sets=[],
    )
    for numbered_row in strength_rows:
        cells = numbered_row.cells
        assert cells.exercise is not None
        assert cells.reps is not None
        workout.sets.append(
            ExerciseSet(
                exercise=cells.exercise,
                weight_lb=cells.weight_lb,
                reps=cells.reps,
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
        headers = [name for name in header if isinstance(name, str)]
        if missing := REQUIRED_COLUMNS - set(headers):
            raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")

        rows_for_date = _matching_rows(rows, header, workout_date)
        if not rows_for_date:
            raise ValueError(f"No workout found for {workout_date}")

        return _workout_from_rows(rows_for_date, workout_date)
    finally:
        workbook.close()
