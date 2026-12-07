"""Checks for installer settings and first-run data-folder validation."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "installer"))

import launcher


class LauncherSetupTests(unittest.TestCase):
    def test_environment_settings_override_saved_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text(json.dumps({
                "LLM_API_KEY": "saved-key",
                "LLM_MODEL": "saved-model",
                "LEGACY_EXPORTS": "saved-exports",
            }), encoding="utf-8")
            settings = launcher.load_settings(
                settings_path=path,
                environment={"LLM_API_KEY": "environment-key", "LLM_MODEL": "environment-model"},
            )
        self.assertEqual(settings["LLM_API_KEY"], "environment-key")
        self.assertEqual(settings["LLM_MODEL"], "environment-model")
        self.assertEqual(settings["LEGACY_EXPORTS"], "saved-exports")

    def test_empty_or_invalid_settings_do_not_break_loader(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text("not json", encoding="utf-8")
            self.assertEqual(launcher.load_settings(settings_path=path, environment={}), {})
            path.write_text("[]", encoding="utf-8")
            self.assertEqual(launcher.load_settings(settings_path=path, environment={}), {})

    def test_folder_validation_explains_missing_required_folders(self):
        with self.assertRaisesRegex(ValueError, "Choose the SAP export folder"):
            launcher.validate_data_folders("", "")

    def test_folder_validation_reports_discovered_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            exports = root / "exports"
            company = root / "company"
            exports.mkdir()
            (company / "Old Product Bom").mkdir(parents=True)
            (company / "price_lists").mkdir()
            for name in launcher.REQUIRED_EXPORTS:
                (exports / name).write_text("fixture", encoding="utf-8")
            (company / "Old Product Bom" / "OldBOM_FY2025_200001.xlsx").touch()
            (company / "price_lists" / "PriceList_100005.xlsx").touch()

            _, _, summary = launcher.validate_data_folders(exports, company)

        self.assertIn("all 6 required SAP export files", summary)
        self.assertIn("1 old BOM workbook", summary)
        self.assertIn("1 price list", summary)


if __name__ == "__main__":
    unittest.main()
