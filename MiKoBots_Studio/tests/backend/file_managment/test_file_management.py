import os
import sys
from pathlib import Path

import pytest

from backend.file_managment import get_source_assets_path, is_bundled
from backend.file_managment.file_management import FileManagement

ASSETS_DIRECTORY = Path(__file__).resolve().parents[3] / "assets"


@pytest.fixture
def management():
    return FileManagement()


@pytest.fixture
def bundled_executable(monkeypatch, tmp_path):
    executable = tmp_path / "application" / "bin" / "mikobots"

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(executable))

    return executable


def test_is_not_bundled_when_running_from_source(management):
    assert management.IsBundled() is False


def test_is_bundled_when_the_interpreter_is_frozen(management, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)

    assert management.IsBundled() is True


def test_source_assets_path_points_to_the_repository_assets_folder(management):
    path = management.SourceAssetsPath("MiKoBots_data", "MiKoBots.zip")

    assert path == str(ASSETS_DIRECTORY / "MiKoBots_data" / "MiKoBots.zip")
    assert os.path.isfile(path)


def test_source_assets_path_without_parts_is_the_assets_folder(management):
    assert management.SourceAssetsPath() == str(ASSETS_DIRECTORY)


def test_language_path_from_source_uses_the_repository_language_folder(management):
    path = management.LanguagePath("en")

    assert path == str(ASSETS_DIRECTORY / "Language" / "en")
    assert os.path.isfile(path + ".json")


def test_language_path_bundled_on_windows_sits_next_to_the_executable(management, bundled_executable):
    management.platform = "Windows"

    path = management.LanguagePath("en")

    assert path == str(bundled_executable.parent / "assets" / "language" / "en")


def test_language_path_bundled_elsewhere_uses_the_resources_folder(management, bundled_executable):
    management.platform = "Darwin"

    path = management.LanguagePath("en")

    assert path == str(bundled_executable.parent.parent / "Resources" / "assets" / "language" / "en")


def test_image_path_from_source_uses_the_repository_images_folder(management):
    path = management.resource_path("mikobot.ico")

    assert path == str(ASSETS_DIRECTORY / "images" / "mikobot.ico")
    assert os.path.isfile(path)


def test_image_path_bundled_on_windows_sits_next_to_the_executable(management, bundled_executable):
    management.platform = "Windows"

    path = management.resource_path("mikobot.ico")

    assert path == str(bundled_executable.parent / "assets" / "images" / "mikobot.ico")


def test_image_path_bundled_elsewhere_uses_the_resources_folder(management, bundled_executable):
    management.platform = "Darwin"

    path = management.resource_path("mikobot.ico")

    assert path == str(bundled_executable.parent.parent / "Resources" / "assets" / "images" / "mikobot.ico")


def test_package_helpers_delegate_to_the_shared_instance(monkeypatch):
    assert is_bundled() is False
    assert get_source_assets_path("images") == str(ASSETS_DIRECTORY / "images")

    monkeypatch.setattr(sys, "frozen", True, raising=False)

    assert is_bundled() is True
