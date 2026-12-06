"""Conservative SQL parsing gate; isolation remains mandatory."""
import sqlglot
from sqlglot import exp


class SQLValidationError(ValueError):
    """Generated SQL violates the read-only policy."""

def validate_select(sql: str) -> str:
    """Accept one SELECT without mutation nodes; does not make execution safe."""
    try:
        statements = sqlglot.parse(sql, read="postgres")
    except sqlglot.errors.ParseError as exc:
        raise SQLValidationError("Invalid SQL") from exc
    if len(statements) != 1 or statements[0] is None:
        raise SQLValidationError("Exactly one SQL statement is required")
    tree = statements[0]
    if not isinstance(tree, exp.Select):
        raise SQLValidationError("Only SELECT statements are allowed")
    forbidden = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter, exp.Command, exp.Into)
    if any(tree.find(kind) for kind in forbidden):
        raise SQLValidationError("Mutation or command is not allowed")
    return tree.sql(dialect="postgres")
