import importlib.util
from importlib.machinery import SourceFileLoader
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest import mock

SCRIPT_PATH = Path(__file__).parents[1] / "chromium-search-sync"
LOADER = SourceFileLoader("chromium_search_sync", str(SCRIPT_PATH))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
chromium_search_sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chromium_search_sync)


def ps_line(command):
    return f"user 123 0.0 0.1 0 0 ?? S 1:00PM 0:00.01 {command}"


class ProcessDetectionTest(unittest.TestCase):
    def test_keysmith_extension_process_is_ignored(self):
        line = ps_line(
            "/Applications/Keysmith.app/Contents/MacOS/Keysmith "
            "chrome-extension://example"
        )

        self.assertTrue(chromium_search_sync.is_keysmith_extension_process(line))

    def test_chrome_with_extension_url_is_not_ignored(self):
        line = ps_line(
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome "
            "chrome-extension://example"
        )

        self.assertFalse(chromium_search_sync.is_keysmith_extension_process(line))

        result = SimpleNamespace(stdout=line)
        with mock.patch.object(
            chromium_search_sync.subprocess, "run", return_value=result
        ):
            with self.assertRaises(SystemExit):
                chromium_search_sync.check_browsers_not_running()

    def test_crashpad_handler_is_ignored(self):
        line = ps_line("/usr/lib/chrome_crashpad_handler --database=/tmp")
        result = SimpleNamespace(stdout=line)

        with mock.patch.object(
            chromium_search_sync.subprocess, "run", return_value=result
        ):
            chromium_search_sync.check_browsers_not_running()


if __name__ == "__main__":
    unittest.main()
