"""Small deterministic dataset profile foundation."""
import pandas as pd


def profile_frame(frame: pd.DataFrame) -> dict:
    """Return shape and column types without inferred analytical claims."""
    return {
        "row_count": len(frame),
        "column_count": len(frame.columns),
        "columns": [{"name": str(name), "dtype": str(dtype)} for name, dtype in frame.dtypes.items()],
    }
