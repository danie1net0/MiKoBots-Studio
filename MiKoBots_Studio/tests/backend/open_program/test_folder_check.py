import json
import platform
import sys
import zipfile
from pathlib import Path

import pytest

from backend.open_program import folder_check


SHIPPED_DATA = Path(__file__).resolve().parents[3] / "assets" / "MiKoBots_data" / "MiKoBots.zip"


def shipped_file(name):
    with zipfile.ZipFile(SHIPPED_DATA) as archive:
        return archive.read(name)


@pytest.fixture
def data_folder(monkeypatch, tmp_path):
    parent_folder = tmp_path / "Documents" / "MyAppData"
    folder = parent_folder / "MiKoBots"

    monkeypatch.setattr(folder_check, "get_path_folder", lambda: str(parent_folder))
    monkeypatch.setattr(folder_check, "get_file_path", lambda file: str(folder) + file)

    return folder


def test_first_run_from_source_extracts_the_repository_data(data_folder):
    folder_check.FolderCheck()

    assert (data_folder / "Robot_library" / "MiKo" / "ROBOT_STL" / "Base_0.STL").is_file()
    assert (data_folder / "settings" / "settings.json").read_bytes() == shipped_file("MiKoBots/settings/settings.json")


def test_first_run_bundled_extracts_the_data_shipped_with_the_executable(data_folder, monkeypatch, tmp_path):
    application_folder = tmp_path / "application"
    bundled_zip = application_folder / "assets" / "MiKoBots_data" / "MiKoBots.zip"
    bundled_zip.parent.mkdir(parents=True)

    with zipfile.ZipFile(bundled_zip, "w") as archive:
        archive.writestr("MiKoBots/bundled_marker.txt", "bundled")

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(application_folder / "mikobots.exe"))
    monkeypatch.setattr(platform, "system", lambda: "Windows")

    folder_check.FolderCheck()

    assert (data_folder / "bundled_marker.txt").read_text() == "bundled"
    assert not (data_folder / "Robot_library" / "MiKo").exists()


def test_existing_data_folder_is_not_overwritten(data_folder):
    data_folder.mkdir(parents=True)

    folder_check.FolderCheck()

    assert not (data_folder / "Robot_library" / "MiKo").exists()
    assert (data_folder / "Robot_library").is_dir()
    assert json.loads((data_folder / "settings" / "settings.json").read_text()) == ["0", "0", "0", "0", "0"]
    assert json.loads((data_folder / "Simulation_library" / "settings.json").read_text()) == []
