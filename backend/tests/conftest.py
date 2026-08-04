import pytest

from bizgraph import config
from bizgraph.project import Project

# Every config.* path the app can read or write to. A test that patches
# only some of these (e.g. just PROJECTS_ROOT) leaves the rest pointing at
# the real backend/data/ directory — and bizgraph.project.load_projects()
# checks the LEGACY_* paths on *every* call, so an unpatched legacy path
# is enough to trigger a real migration (moving the user's actual data)
# during a test run. Always patch the full set.
_DATA_PATH_ATTRS = [
    "DATA_DIR",
    "PROJECTS_ROOT",
    "PROJECTS_REGISTRY_PATH",
    "SETTINGS_PATH",
    "LEGACY_UPLOADS_DIR",
    "LEGACY_CHUNKS_DIR",
    "LEGACY_EXTRACTIONS_DIR",
    "LEGACY_MANIFEST_PATH",
    "LEGACY_GRAPH_PATH",
    "LEGACY_RESOLUTION_CACHE_PATH",
    "LEGACY_EMBEDDINGS_PATH",
]


@pytest.fixture
def isolated_data_paths(tmp_path, monkeypatch):
    """Redirects every data-related config.* path into tmp_path, so no
    test can read or write the real backend/data/ directory — including
    via the legacy-migration check inside load_projects(), which runs on
    every call regardless of which single path a test thinks it patched."""
    data_dir = tmp_path / "data"
    monkeypatch.setattr(config, "DATA_DIR", data_dir)
    monkeypatch.setattr(config, "PROJECTS_ROOT", data_dir / "projects")
    monkeypatch.setattr(config, "PROJECTS_REGISTRY_PATH", data_dir / "projects.json")
    monkeypatch.setattr(config, "SETTINGS_PATH", data_dir / "settings.json")
    monkeypatch.setattr(config, "LEGACY_UPLOADS_DIR", data_dir / "uploads")
    monkeypatch.setattr(config, "LEGACY_CHUNKS_DIR", data_dir / "chunks")
    monkeypatch.setattr(config, "LEGACY_EXTRACTIONS_DIR", data_dir / "extractions")
    monkeypatch.setattr(config, "LEGACY_MANIFEST_PATH", data_dir / "manifest.json")
    monkeypatch.setattr(config, "LEGACY_GRAPH_PATH", data_dir / "graph.json")
    monkeypatch.setattr(config, "LEGACY_RESOLUTION_CACHE_PATH", data_dir / "resolution_cache.json")
    monkeypatch.setattr(config, "LEGACY_EMBEDDINGS_PATH", data_dir / "embeddings.json")
    return data_dir


@pytest.fixture
def project(isolated_data_paths):
    """An isolated Project backed by a tmp_path directory tree, so tests
    never touch the real data/projects/ directory."""
    p = Project(id="test-project", name="Test Project", provider="ollama")
    p.ensure_dirs()
    return p
