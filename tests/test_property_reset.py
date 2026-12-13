import json

import pytest

from src.property_reset import (
    InfraiClient,
    InfraiError,
    InspectionReminder,
    MaintenanceRequest,
    PropertyResetService,
    ResetRequest,
    TenantDocument,
)


def test_reset_sends_account_request_and_property_context():
    calls = []

    def transport(method, url, headers, body):
        calls.append((method, url, json.loads(body)))
        if url.endswith("reset_request"):
            return 200, {}, b'{"ok":true,"data":{"request_id":"r-1"},"error":null,"metadata":{}}'
        return 200, {}, b'{"ok":true,"data":{"message_id":"m-1"},"error":null,"metadata":{}}'

    service = PropertyResetService(InfraiClient("env-key", transport=transport))
    result = service.request_reset(ResetRequest(
        email="tenant@example.com",
        maintenance=[MaintenanceRequest("A-12", "Leaking tap")],
        documents=[TenantDocument("lease.pdf", "lease", True)],
        inspections=[InspectionReminder("A-12", "2026-11-01", "annual")],
    ))

    assert result["message_id"] == "m-1"
    assert result["property_context"]["maintenance"][0]["unit"] == "A-12"
    assert calls[0][0] == calls[1][0] == "POST"
    assert calls[0][2] == {"email": "tenant@example.com"}
    assert calls[1][2]["to"] == "tenant@example.com"


def test_envelope_rejection_is_preserved():
    def transport(method, url, headers, body):
        return 400, {}, b'{"ok":false,"data":null,"error":{"code":"INVALID_ARGUMENT"},"metadata":{}}'

    with pytest.raises(InfraiError) as caught:
        InfraiClient("env-key", transport=transport).call("POST", "/v1/auth/password/reset_request", {"email": "x"})
    assert caught.value.code == "INVALID_ARGUMENT"
    assert caught.value.status == 400
