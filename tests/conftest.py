"""Shared pytest fixtures for Lume."""

import pytest


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
