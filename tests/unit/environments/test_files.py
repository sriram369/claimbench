from agent_reliability_bench.environments import FileEnvironment, StoredFile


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
