from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock

from src.harness.session import DASHBOARD_URL, check_dashboard, check_profile


class SessionCheckTests(IsolatedAsyncioTestCase):
    async def test_missing_profile_is_not_created(self):
        with TemporaryDirectory() as directory:
            profile = Path(directory) / "absent"
            with self.assertRaises(FileNotFoundError):
                await check_profile(profile)
            self.assertFalse(profile.exists())

    async def test_login_redirect_is_not_authenticated(self):
        page = Mock(url="https://www.overleaf.com/login", goto=AsyncMock())
        with self.assertRaises(RuntimeError):
            await check_dashboard(page)
        page.locator.assert_not_called()

    async def test_dashboard_check_does_not_enumerate_projects(self):
        page = Mock(url=DASHBOARD_URL, goto=AsyncMock())
        page.locator.return_value.wait_for = AsyncMock()
        await check_dashboard(page)
        page.locator.return_value.wait_for.assert_awaited_once()
        page.evaluate.assert_not_called()
