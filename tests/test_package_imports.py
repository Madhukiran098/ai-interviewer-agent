import importlib
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_application_packages_resolve_from_project_root():
    expected_paths = {
        "app": "app/__init__.py",
        "app.auth_ui": "app/auth_ui.py",
        "app.models": "app/models/__init__.py",
        "app.models.database": "app/models/database.py",
        "app.services": "app/services/__init__.py",
        "app.services.auth_service": "app/services/auth_service.py",
    }

    for module_name, relative_path in expected_paths.items():
        module = importlib.import_module(module_name)
        assert Path(module.__file__).resolve() == PROJECT_ROOT / relative_path
