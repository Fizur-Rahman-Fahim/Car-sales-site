import json
import logging

from apps.core.monitoring import StructuredJsonFormatter, scrub_sentry_event


def test_sentry_scrubber_removes_personal_data_and_request_payloads():
    event = {
        "user": {"email": "customer@example.test", "ip_address": "192.0.2.1"},
        "request": {
            "url": "https://api.example.test/auth/reset?token=secret",
            "headers": {"Cookie": "access_token=secret"},
            "data": {"password": "secret"},
            "cookies": {"access_token": "secret"},
            "env": {"HTTP_AUTHORIZATION": "Bearer secret"},
            "query_string": "token=secret",
        },
        "extra": {"email": "customer@example.test"},
        "breadcrumbs": {"values": [{"message": "token=secret"}]},
        "contexts": {"user": {"email": "customer@example.test"}, "runtime": {}},
    }

    scrubbed = scrub_sentry_event(event, {})

    assert scrubbed is event
    assert "user" not in scrubbed
    assert "extra" not in scrubbed
    assert "breadcrumbs" not in scrubbed
    assert "request" not in scrubbed
    assert "user" not in scrubbed["contexts"]


def test_structured_logs_redact_secrets_and_email_addresses():
    record = logging.LogRecord(
        "api",
        logging.INFO,
        __file__,
        1,
        "Login failed password=%s email=%s phone=%s",
        ("hidden-value", "customer@example.test", "01712345678"),
        None,
    )

    payload = json.loads(StructuredJsonFormatter().format(record))

    assert payload["level"] == "INFO"
    assert payload["logger"] == "api"
    assert "hidden-value" not in payload["message"]
    assert "customer@example.test" not in payload["message"]
    assert "01712345678" not in payload["message"]
    assert "[REDACTED]" in payload["message"]


def test_structured_logs_redact_authorization_and_cookie_headers():
    record = logging.LogRecord(
        "api",
        logging.INFO,
        __file__,
        1,
        "Authorization: Bearer bearer-secret Cookie: access=first; refresh=second",
        (),
        None,
    )

    message = json.loads(StructuredJsonFormatter().format(record))["message"]

    assert "bearer-secret" not in message
    assert "first" not in message
    assert "second" not in message
