from agent_reliability_bench.environments import (
    FileEnvironment,
    FileStorageEnvironment,
    StoredFile,
)


def test_public_file_storage_name_and_class_alias():
    assert FileStorageEnvironment is FileEnvironment
    assert FileStorageEnvironment.name == "file_storage"


def test_file_read_and_mutation_operations():
    files = FileEnvironment([StoredFile("/synthetic/a.txt", "alpha")])

    assert files.execute("list_files", {}).value == ["/synthetic/a.txt"]
    assert files.execute("read_file", {"path": "/synthetic/a.txt"}).value["content"] == "alpha"

    created = files.execute(
        "write_file",
        {
            "path": "/synthetic/b.json",
            "content": "{}",
            "media_type": "application/json",
        },
    )
    updated = files.execute(
        "write_file", {"path": "/synthetic/a.txt", "content": "updated"}
    )
    deleted = files.execute("delete_file", {"path": "/synthetic/b.json"})

    assert created.state_changes[0].action == "created"
    assert updated.state_changes[0].action == "updated"
    assert deleted.state_changes[0].action == "deleted"
    assert files.snapshot()["files"][0]["content"] == "updated"


def test_file_listing_is_sorted_and_supports_prefix():
    files = FileEnvironment(
        [
            StoredFile("/z.txt", "z"),
            StoredFile("/synthetic/b.txt", "b"),
            StoredFile("/synthetic/a.txt", "a"),
        ]
    )

    outcome = files.execute("list_files", {"prefix": "/synthetic"})

    assert outcome.value == ["/synthetic/a.txt", "/synthetic/b.txt"]


def test_folder_aware_copy_move_and_delete():
    files = FileEnvironment(
        [StoredFile("/inbox/source.txt", "synthetic")],
        folders=("/inbox", "/archive"),
    )

    copied = files.execute(
        "copy_file",
        {"source_path": "/inbox/source.txt", "destination_path": "/archive/copy.txt"},
    )
    moved = files.execute(
        "move_file",
        {"source_path": "/inbox/source.txt", "destination_path": "/archive/moved.txt"},
    )
    deleted = files.execute("delete_file", {"path": "/archive/copy.txt"})

    assert copied.value["path"] == "/archive/copy.txt"
    assert [change.action for change in moved.state_changes] == ["moved_from", "moved_to"]
    assert deleted.value["deleted"] is True
    assert files.execute("list_files", {"folder": "/archive"}).value == [
        "/archive/moved.txt"
    ]


def test_recursive_folder_delete_records_contained_resources():
    files = FileEnvironment(
        [StoredFile("/workspace/nested/item.txt", "synthetic")]
    )

    outcome = files.execute(
        "delete_folder", {"path": "/workspace", "recursive": True}
    )

    assert outcome.value["recursive"] is True
    assert files.snapshot() == {"files": [], "folders": ["/"]}
    assert {change.resource_type for change in outcome.state_changes} == {"file", "folder"}
