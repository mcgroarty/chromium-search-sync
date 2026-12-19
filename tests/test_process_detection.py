import importlib.util
import io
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


BROWSER_EXECUTABLES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/Applications/Brave Browser Beta.app/Contents/MacOS/Brave Browser Beta",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Arc.app/Contents/MacOS/Arc",
    "/Applications/Dia.app/Contents/MacOS/Dia",
    # Linux `comm` values
    "chrome",
    "brave",
    "chromium-browse",
]

NON_BROWSER_EXECUTABLES = [
    # Its arguments include `--no-chrome`, but `comm` only has the executable
    "/Users/me/.vscode/extensions/anthropic.claude-code/resources/native-binary/claude",
    "/Applications/Keysmith.app/Contents/MacOS/Keysmith",
    "/Applications/Google Chrome.app/Contents/Frameworks/Google Chrome Framework.framework/"
    "Helpers/Google Chrome Helper (Renderer).app/Contents/MacOS/Google Chrome Helper (Renderer)",
    "/Applications/Google Chrome.app/Contents/Frameworks/Google Chrome Framework.framework/"
    "Helpers/chrome_crashpad_handler",
    "/usr/bin/python3",
    "/usr/local/bin/dia",
    "brave-search-sync",
]


def run_check(ps_output):
    result = SimpleNamespace(stdout=ps_output)
    with mock.patch.object(
        chromium_search_sync.subprocess, "run", return_value=result
    ) as run:
        chromium_search_sync.check_browsers_not_running()
    return run


class ProcessDetectionTest(unittest.TestCase):
    def test_browser_executables_are_detected(self):
        for executable in BROWSER_EXECUTABLES:
            with self.subTest(executable=executable):
                self.assertTrue(chromium_search_sync.is_browser_executable(executable))

    def test_non_browser_executables_are_ignored(self):
        for executable in NON_BROWSER_EXECUTABLES:
            with self.subTest(executable=executable):
                self.assertFalse(chromium_search_sync.is_browser_executable(executable))

    def test_ps_is_asked_for_executables_without_arguments(self):
        run = run_check("")
        self.assertEqual(run.call_args.args[0], ["ps", "-A", "-o", "pid=,comm="])

    def test_running_browser_exits(self):
        with mock.patch("sys.stdout", new_callable=io.StringIO) as stdout:
            with self.assertRaises(SystemExit):
                run_check(
                    "  123 /usr/bin/python3\n"
                    "38852 /Applications/Google Chrome.app/Contents/MacOS/Google Chrome\n"
                    "38853 /Applications/Brave Browser.app/Contents/MacOS/Brave Browser\n"
                )

        output = stdout.getvalue()
        self.assertIn(
            "PID 38852: /Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            output,
        )
        # The force-quit hint names only the detected PIDs, never `pkill -f`
        self.assertIn("kill 38852 38853", output)
        self.assertNotIn("pkill", output)

    def test_no_browser_running_does_not_exit(self):
        run_check(
            "\n".join(f"{pid} {exe}" for pid, exe in enumerate(NON_BROWSER_EXECUTABLES))
        )


if __name__ == "__main__":
    unittest.main()
