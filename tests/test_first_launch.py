import errno
import unittest
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.storage.locking import publication_lock


class FirstLaunchTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "official-download.json").write_text(
            '{"first_year": 2023, "last_year": 2024}'
        )
        self.ready("current")
        self.ready("historical/2023")
        self.app = AppTest.from_string(
            "from pathlib import Path\n"
            "import streamlit as st\n"
            "from src.storage.first_launch import first_launch\n"
            f"first_launch(Path({str(self.root)!r}))\n"
            "st.title('Dashboard')"
        )

    def ready(self, name):
        for path in (
            self.root / f"data/cleaned/{name}.parquet",
            self.root / f"data/quality/{Path(name).name}.json",
        ):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()

    def test_waits_for_writer_then_opens_dashboard_without_downloading_again(self):
        with ExitStack() as writer, patch("src.storage.first_launch.fetch_year") as fetch:
            writer.enter_context(publication_lock(self.root / "data/update.lock"))

            def finish_writer(seconds):
                self.ready("historical/2024")
                writer.close()

            with patch("src.storage.first_launch.sleep", side_effect=finish_writer) as wait:
                self.app.run(timeout=15)
            wait.assert_called_once()
            fetch.assert_not_called()
            self.assertFalse(self.app.exception)
            self.assertFalse(self.app.error)
            self.assertEqual(self.app.title[0].value, "Dashboard")

    def test_network_error_still_offers_retry_and_skips_ready_years(self):
        error = BlockingIOError(errno.EAGAIN, "Network unavailable")
        with patch("src.storage.first_launch.fetch_year", side_effect=error) as fetch:
            with patch("src.storage.first_launch.sleep", side_effect=AssertionError):
                self.app.run(timeout=15)
        self.assertFalse(self.app.exception)
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(fetch.call_args.args[0], 2024)
        self.assertIn("Network unavailable", self.app.error[0].value)
        self.assertEqual(self.app.button[0].label, "Retry")
