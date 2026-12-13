from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Any, Callable


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass
class MaintenanceRequest:
    unit: str
    description: str
    priority: str = "normal"


@dataclass
class TenantDocument:
    name: str
    document_type: str
    verified: bool = False


@dataclass
class InspectionReminder:
    unit: str
    due_on: str
    label: str


@dataclass
class ResetRequest:
    email: str
    maintenance: list[MaintenanceRequest] = field(default_factory=list)
    documents: list[TenantDocument] = field(default_factory=list)
    inspections: list[InspectionReminder] = field(default_factory=list)


class InfraiClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc/v1", transport: Callable[..., Any] | None = None):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.transport = transport or self._request

    def _request(self, method: str, url: str, headers: dict[str, str], body: bytes) -> tuple[int, dict[str, str], bytes]:
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as error:
            return error.code, dict(error.headers), error.read()

    def call(self, method: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(3):
            status, response_headers, raw = self.transport(method, self.base_url + path, headers, body)
            envelope = json.loads(raw.decode("utf-8"))
            if envelope.get("ok") is True:
                return envelope
            if status == 429 and attempt < 2:
                delay = float(response_headers.get("Retry-After", 2**attempt))
                time.sleep(delay)
                continue
            error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
            raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
        raise InfraiError("REQUEST_REJECTED", {}, 429)


class PropertyResetService:
    def __init__(self, client: InfraiClient):
        self.client = client

    def request_reset(self, request: ResetRequest) -> dict[str, Any]:
        if not request.email.strip() or "@" not in request.email:
            raise ValueError("email must be a valid address")
        reset = self.client.call("POST", "/v1/auth/password/reset_request", {"email": request.email})
        message = self.client.call(
            "POST",
            "/v1/email/send",
            {
                "to": request.email,
                "subject": "Property account password reset",
                "body": "Use the password reset link from your property account portal.",
            },
        )
        return {
            "email": request.email,
            "reset": reset["data"],
            "message_id": message["data"]["message_id"],
            "property_context": {
                "maintenance": [asdict(item) for item in request.maintenance],
                "documents": [asdict(item) for item in request.documents],
                "inspections": [asdict(item) for item in request.inspections],
            },
        }


def build_service() -> PropertyResetService:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("INFRAI_API_KEY is required")
    return PropertyResetService(InfraiClient(key, base_url="https://api.infrai.cc/v1"))


if __name__ == "__main__":
    result = build_service().request_reset(ResetRequest(email=os.environ.get("RESET_EMAIL", "tenant@example.com")))
    print(json.dumps(result, indent=2))
