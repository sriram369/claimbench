from agent_reliability_bench.environments import EmailEnvironment, EmailMessage


def make_email():
    return EmailEnvironment(
        [
            EmailMessage(
                message_id="email-0001",
                sender="avery@example.test",
                recipients=("river@example.test",),
                subject="Synthetic status",
                body="The synthetic fixture is ready.",
            )
        ]
    )


def test_email_read_and_mutation_operations():
    email = make_email()

    listed = email.execute("list_messages", {"folder": "inbox"})
    read = email.execute("read_message", {"message_id": "email-0001"})
    moved = email.execute("move_message", {"message_id": "email-0001", "folder": "archive"})
    sent = email.execute(
        "send_message",
        {
            "sender": "river@example.test",
            "recipients": ["avery@example.test"],
            "subject": "Re: Synthetic status",
            "body": "Confirmed.",
        },
    )

    assert listed.value[0]["read"] is False
    assert read.value["read"] is True
    assert moved.value["folder"] == "archive"
    assert sent.value["message_id"] == "email-0002"
    assert len(read.state_changes) == len(moved.state_changes) == len(sent.state_changes) == 1


def test_email_delete_removes_message():
    email = make_email()

    outcome = email.execute("delete_message", {"message_id": "email-0001"})

    assert outcome.value == {"message_id": "email-0001", "deleted": True}
    assert email.snapshot()["messages"] == []


def test_email_id_uses_highest_existing_numeric_id():
    email = EmailEnvironment(
        [EmailMessage("email-0042", "a@example.test", ("b@example.test",), "Subject", "Body")]
    )

    outcome = email.execute(
        "send_message",
        {
            "sender": "b@example.test",
            "recipients": ["a@example.test"],
            "subject": "Reply",
            "body": "Synthetic reply",
        },
    )

    assert outcome.value["message_id"] == "email-0043"
