"""Schemathesis conformance checks for GET endpoints."""

import pytest
import schemathesis
from hypothesis import settings
from starlette.testclient import TestClient

from app.config import get_settings
from app.main import app

pytestmark = pytest.mark.conformance

ADMIN_TOKEN = "conformance-admin-token"
schema = schemathesis.openapi.from_asgi("/openapi.json", app).include(method="GET")


@schema.parametrize()
@settings(max_examples=10, deadline=None)
def test_get_responses_match_openapi(case: schemathesis.Case) -> None:
    """Generate authenticated GET requests and validate their API responses."""
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("STORAGE_BACKEND", "memory")
        monkeypatch.setenv("ADMIN_TEST_TOKEN", ADMIN_TOKEN)
        monkeypatch.setenv("ADMIN_TEST_USER_ID", "3")

        get_settings.cache_clear()
        try:
            with TestClient(app) as client:
                case.call_and_validate(
                    app=client.app,
                    headers={"Authorization": f"Bearer {ADMIN_TOKEN}"},
                    excluded_checks=[schemathesis.checks.allow_header_conformance],
                )
        finally:
            get_settings.cache_clear()
