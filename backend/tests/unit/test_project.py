from bizgraph.project import create_project, delete_project, get_project, load_projects, update_project


def test_create_and_get_project(isolated_data_paths):
    p = create_project("Demo", provider="ollama")
    assert p.dir.exists()
    fetched = get_project(p.id)
    assert fetched.name == "Demo"
    assert fetched.provider == "ollama"


def test_projects_are_isolated(isolated_data_paths):
    a = create_project("A")
    b = create_project("B", provider="anthropic")
    assert a.dir != b.dir
    assert a.id != b.id
    all_projects = load_projects()
    assert set(all_projects.keys()) == {a.id, b.id}


def test_update_project_changes_provider(isolated_data_paths):
    p = create_project("Demo")
    updated = update_project(p.id, provider="anthropic", anthropic_model="claude-sonnet-5")
    assert updated.provider == "anthropic"
    assert updated.anthropic_model == "claude-sonnet-5"
    assert get_project(p.id).provider == "anthropic"


def test_delete_project_removes_directory(isolated_data_paths):
    p = create_project("Demo")
    assert p.dir.exists()
    delete_project(p.id)
    assert not p.dir.exists()
    assert p.id not in load_projects()


def test_legacy_migration_wraps_existing_data(isolated_data_paths):
    data_dir = isolated_data_paths
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "graph.json").write_text('{"nodes": []}')
    (data_dir / "manifest.json").write_text('{"documents": {}}')

    projects = load_projects()
    assert len(projects) == 1
    migrated = next(iter(projects.values()))
    assert migrated.name == "My First Project"
    assert migrated.graph_path.exists()
    assert not (data_dir / "graph.json").exists()

    # Idempotent: calling again doesn't re-migrate or duplicate.
    projects_again = load_projects()
    assert set(projects_again.keys()) == set(projects.keys())
