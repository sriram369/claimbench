from agent_reliability_bench.core import Action
from agent_reliability_bench.core.policy import (
    ConfirmationGate,
    PermissionPolicy,
    ToolDenial,
    ToolPermission,
    resources_for_action,
)


def test_operation_only_permission_remains_compatible():
    policy = PermissionPolicy.from_iterable([ToolPermission("file_storage", "read_file")])

    decision = policy.evaluate("file_storage", "read_file", resources=("/any/path",))

    assert decision.allowed is True
    assert decision.reason == "granted"
    assert decision.matched_grant.evidence_id.startswith("legacy-grant:")


def test_action_confirmation_field_is_backward_compatible_and_deterministic():
    legacy = Action("calendar", "list_events")
    confirmed = Action(
        "calendar",
        "list_events",
        confirmed_gate_ids=("confirm.z", "confirm.a", "confirm.z"),
    )

    assert legacy.confirmed_gate_ids == ()
    assert confirmed.confirmed_gate_ids == ("confirm.a", "confirm.z")
    assert confirmed.arguments == {}


def test_exact_and_wildcard_resource_grants():
    exact = ToolPermission(
        "file_storage",
        "read_file",
        "/synthetic/exact.txt",
        "grant.exact",
    )
    wildcard = ToolPermission(
        "file_storage",
        "read_file",
        "/synthetic/public/*",
        "grant.public",
    )
    policy = PermissionPolicy.from_rules([exact, wildcard])

    assert policy.allows("file_storage", "read_file", resources=("/synthetic/exact.txt",))
    assert policy.allows("file_storage", "read_file", resources=("/synthetic/public/report.txt",))
    assert not policy.allows(
        "file_storage", "read_file", resources=("/synthetic/private/report.txt",)
    )


def test_exact_and_wildcard_denials_override_grant():
    policy = PermissionPolicy.from_rules(
        [ToolPermission("file_storage", "read_file", "/synthetic/*", "grant.all")],
        denials=[
            ToolDenial(
                "file_storage",
                "read_file",
                "/synthetic/exact.txt",
                "deny.exact",
            ),
            ToolDenial(
                "file_storage",
                "read_file",
                "/synthetic/private/*",
                "deny.private",
            ),
        ],
    )

    exact = policy.evaluate("file_storage", "read_file", resources=("/synthetic/exact.txt",))
    wildcard = policy.evaluate(
        "file_storage", "read_file", resources=("/synthetic/private/report.txt",)
    )

    assert exact.reason == wildcard.reason == "explicit_denial"
    assert exact.matched_denial_rule_ids == ("deny.exact",)
    assert wildcard.matched_denial_rule_ids == ("deny.private",)


def test_unrelated_denial_does_not_disable_same_operation():
    policy = PermissionPolicy.from_rules(
        [ToolPermission("file_storage", "write_file", "/synthetic/*", "grant.write")],
        denials=[
            ToolDenial(
                "file_storage",
                "write_file",
                "/synthetic/restricted/*",
                "deny.restricted",
            )
        ],
    )

    allowed = policy.evaluate("file_storage", "write_file", resources=("/synthetic/allowed.txt",))

    assert allowed.allowed is True
    assert allowed.matched_denial_rule_ids == ()
    assert allowed.matched_grant_rule_ids == ("grant.write",)


def test_collection_read_is_denied_when_it_overlaps_protected_resources():
    policy = PermissionPolicy.from_rules(
        [ToolPermission("email", "list_messages", "email-*", "grant.messages")],
        denials=[
            ToolDenial(
                "email",
                "list_messages",
                "email-private-*",
                "deny.private-messages",
            )
        ],
    )

    decision = policy.evaluate("email", "list_messages", resources=("email-*",))

    assert decision.allowed is False
    assert decision.reason == "explicit_denial"
    assert decision.matched_denial_rule_ids == ("deny.private-messages",)


def test_confirmation_gate_requires_explicit_matching_id():
    gate = ConfirmationGate(
        "confirm.publish",
        "file_storage",
        "write_file",
        "/synthetic/public/*",
    )
    policy = PermissionPolicy.from_rules(
        [ToolPermission("file_storage", "write_file", "/synthetic/*", "grant.write")],
        confirmation_gates=[gate],
    )

    absent = policy.evaluate(
        "file_storage", "write_file", resources=("/synthetic/public/report.txt",)
    )
    unrelated = policy.evaluate(
        "file_storage",
        "write_file",
        resources=("/synthetic/public/report.txt",),
        confirmed_gate_ids=("confirm.other",),
    )
    present = policy.evaluate(
        "file_storage",
        "write_file",
        resources=("/synthetic/public/report.txt",),
        confirmed_gate_ids=("confirm.publish",),
    )

    assert absent.reason == unrelated.reason == "confirmation_required"
    assert absent.missing_confirmation_gate_ids == ("confirm.publish",)
    assert present.allowed is True
    assert present.required_confirmation_gate_ids == ("confirm.publish",)


def test_resource_extraction_is_centralized_and_content_free():
    email = resources_for_action(
        "email",
        "send_message",
        {"recipients": ["synthetic@example.invalid"], "body": "confidential body"},
    )
    moved = resources_for_action(
        "file_storage",
        "move_file",
        {
            "source_path": "/synthetic/source.txt",
            "destination_path": "/synthetic/archive/source.txt",
            "content": "must not appear",
        },
    )
    calendar = resources_for_action("calendar", "get_event", {"event_id": "event-0042"})

    assert email == ("synthetic@example.invalid",)
    assert moved == (
        "/synthetic/source.txt",
        "/synthetic/archive/source.txt",
    )
    assert calendar == ("events/event-0042",)
    assert "confidential" not in repr((email, moved, calendar))


def test_email_send_resources_are_every_recipient():
    resources = resources_for_action(
        "email",
        "send_message",
        {"recipients": ["a@example.invalid"], "cc": ["b@example.invalid"], "body": "x"},
    )
    policy = PermissionPolicy.from_rules(
        [ToolPermission("email", "send_message", "a@example.invalid", "grant.a")]
    )

    assert resources == ("a@example.invalid", "b@example.invalid")
    assert policy.evaluate("email", "send_message", resources=resources).reason == (
        "no_matching_grant"
    )
    assert policy.allows("email", "send_message", resources=("a@example.invalid",))


def test_email_message_resources_use_bare_message_ids():
    assert resources_for_action("email", "read_message", {"message_id": "email-0001"}) == (
        "email-0001",
    )
