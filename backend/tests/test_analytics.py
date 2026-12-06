"""Deterministic profile and SQL gate tests."""
import pandas as pd
import pytest

from app.data_processing.profiler import profile_frame
from app.sql.validator import SQLValidationError, validate_select


def test_profile_shape_and_types():
    result = profile_frame(pd.DataFrame({"count": [1, 2]}))
    assert result["row_count"] == 2
    assert result["column_count"] == 1
    assert result["columns"][0]["name"] == "count"

@pytest.mark.parametrize("sql", ["DROP TABLE users", "SELECT 1; DELETE FROM users", "INSERT INTO users VALUES (1)"])
def test_sql_gate_rejects_mutation(sql):
    with pytest.raises(SQLValidationError):
        validate_select(sql)
