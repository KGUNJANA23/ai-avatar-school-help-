import asyncio

from app.api.v1.health import health_check


def test_health_check_returns_healthy() -> None:
    assert asyncio.run(health_check()) == {"status": "healthy"}
