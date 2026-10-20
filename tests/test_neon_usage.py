import ast
from pathlib import Path


def test_healthcheck_does_not_query_the_serverless_database():
    root = Path(__file__).parents[1]
    module = ast.parse((root / "src/jobfit/web.py").read_text())
    healthcheck = next(
        node
        for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "healthcheck"
    )
    referenced_names = {
        node.id for node in ast.walk(healthcheck) if isinstance(node, ast.Name)
    }
    assert "SessionFactory" not in referenced_names
    assert "engine" not in referenced_names
