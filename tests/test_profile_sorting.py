import importlib.util
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path


SCRIPT_PATH = Path(__file__).parents[1] / "chromium-search-sync"
LOADER = SourceFileLoader("chromium_search_sync", str(SCRIPT_PATH))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
chromium_search_sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chromium_search_sync)


class ProfileSortingTests(unittest.TestCase):
    def test_profile_directories_sort_numerically(self):
        profile_dirs = [
            Path("Profile Backup"),
            Path("Profile  3"),
            Path("Profile 10"),
            Path("System Profile"),
            Path("Profile 2"),
            Path("Default"),
            Path("Profile 1"),
        ]

        sorted_names = [
            profile_dir.name
            for profile_dir in sorted(
                profile_dirs,
                key=chromium_search_sync._sort_profile_dirs_key,
            )
        ]

        self.assertEqual(
            sorted_names,
            [
                "Default",
                "System Profile",
                "Profile 1",
                "Profile 2",
                "Profile 10",
                "Profile  3",
                "Profile Backup",
            ],
        )

    def test_combined_output_sorts_source_profiles_by_directory(self):
        shortcuts = [
            {
                "name": "Example",
                "keyword": "ex",
                "url": "https://example.com/?q={searchTerms}",
                "last_modified": 1,
                "profile_name": profile_name,
                "profile_path": f"/browser/{profile_dir}",
            }
            for profile_dir, profile_name in [
                ("Profile 10", "Ten"),
                ("Profile 2", "Two"),
                ("Profile 1", "One"),
            ]
        ]

        sorted_profiles = sorted(
            shortcuts,
            key=chromium_search_sync._sort_profile_metadata_key,
        )

        self.assertEqual(
            [profile["profile_name"] for profile in sorted_profiles],
            ["One", "Two", "Ten"],
        )


if __name__ == "__main__":
    unittest.main()
