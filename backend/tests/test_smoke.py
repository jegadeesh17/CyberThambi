import app


def test_app_package_imports() -> None:
    """Smoke check that the backend application package is importable."""
    assert app is not None
