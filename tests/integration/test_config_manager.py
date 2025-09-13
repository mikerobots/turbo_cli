#!/usr/bin/env python3
"""
Integration test for config_manager library

Tests configuration loading, typed access, validation, and persistence.
"""

import sys
import json
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Any

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from libs.config_manager import (
    ConfigManager,
    ConfigFormat,
    ConfigValue,
    load_config,
    get_default_config,
    create_config
)


class TestConfigManager(unittest.TestCase):
    """Test ConfigManager functionality"""

    def setUp(self):
        """Create temporary config file for testing"""
        self.temp_file = tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False
        )

        self.test_config = {
            "app": {
                "name": "Test App",
                "version": "2.0.0",
                "debug": True
            },
            "llm_server": {
                "host": "testhost",
                "port": 9090,
                "endpoint": "/test/endpoint",
                "temperature": 0.5,
                "max_tokens": 1024
            },
            "features": {
                "enabled": ["feature1", "feature2"],
                "settings": {
                    "timeout": 30,
                    "retry": True
                }
            }
        }

        json.dump(self.test_config, self.temp_file)
        self.temp_file.close()

        self.config = ConfigManager(self.temp_file.name)

    def tearDown(self):
        """Clean up temporary file"""
        Path(self.temp_file.name).unlink(missing_ok=True)

    # Basic access tests

    def test_get_basic_values(self):
        """Test getting basic configuration values"""
        self.assertEqual(self.config.get("app.name"), "Test App")
        self.assertEqual(self.config.get("app.version"), "2.0.0")
        self.assertTrue(self.config.get("app.debug"))

    def test_get_with_defaults(self):
        """Test getting values with defaults"""
        self.assertEqual(self.config.get("nonexistent", "default"), "default")
        self.assertIsNone(self.config.get("nonexistent"))

    def test_get_nested_values(self):
        """Test getting nested configuration values"""
        self.assertEqual(self.config.get("llm_server.host"), "testhost")
        self.assertEqual(self.config.get("llm_server.port"), 9090)
        self.assertEqual(self.config.get("features.settings.timeout"), 30)

    # Typed accessor tests

    def test_get_str(self):
        """Test string accessor"""
        self.assertEqual(self.config.get_str("app.name"), "Test App")
        self.assertEqual(self.config.get_str("app.debug"), "True")
        self.assertEqual(self.config.get_str("nonexistent", "default"), "default")

    def test_get_int(self):
        """Test integer accessor"""
        self.assertEqual(self.config.get_int("llm_server.port"), 9090)
        self.assertEqual(self.config.get_int("features.settings.timeout"), 30)
        self.assertEqual(self.config.get_int("nonexistent", 42), 42)

    def test_get_float(self):
        """Test float accessor"""
        self.assertEqual(self.config.get_float("llm_server.temperature"), 0.5)
        self.assertEqual(self.config.get_float("llm_server.port"), 9090.0)
        self.assertEqual(self.config.get_float("nonexistent", 3.14), 3.14)

    def test_get_bool(self):
        """Test boolean accessor"""
        self.assertTrue(self.config.get_bool("app.debug"))
        self.assertTrue(self.config.get_bool("features.settings.retry"))
        self.assertFalse(self.config.get_bool("nonexistent"))

    def test_get_list(self):
        """Test list accessor"""
        features = self.config.get_list("features.enabled")
        self.assertEqual(features, ["feature1", "feature2"])
        self.assertEqual(self.config.get_list("nonexistent", ["default"]), ["default"])

    def test_get_dict(self):
        """Test dictionary accessor"""
        settings = self.config.get_dict("features.settings")
        self.assertEqual(settings["timeout"], 30)
        self.assertTrue(settings["retry"])
        self.assertEqual(self.config.get_dict("nonexistent", {"key": "value"}), {"key": "value"})

    # Section management tests

    def test_get_section(self):
        """Test getting configuration sections"""
        llm_section = self.config.get_section("llm_server")
        self.assertEqual(llm_section["host"], "testhost")
        self.assertEqual(llm_section["port"], 9090)

    def test_update_section(self):
        """Test updating configuration sections"""
        updates = {
            "host": "newhost",
            "port": 7070,
            "new_field": "new_value"
        }
        self.config.update_section("llm_server", updates)

        self.assertEqual(self.config.get("llm_server.host"), "newhost")
        self.assertEqual(self.config.get("llm_server.port"), 7070)
        self.assertEqual(self.config.get("llm_server.new_field"), "new_value")

    # Set and save tests

    def test_set_values(self):
        """Test setting configuration values"""
        self.config.set("app.name", "Updated App")
        self.assertEqual(self.config.get("app.name"), "Updated App")

        self.config.set("new.nested.value", 123)
        self.assertEqual(self.config.get("new.nested.value"), 123)

    def test_save_and_reload(self):
        """Test saving and reloading configuration"""
        self.config.set("app.name", "Saved App")
        self.config.save()

        # Create new instance from same file
        config2 = ConfigManager(self.temp_file.name)
        self.assertEqual(config2.get("app.name"), "Saved App")

    # Validation tests

    def test_add_validator(self):
        """Test adding and using validators"""
        # Add port validator
        self.config.add_validator(
            "llm_server.port",
            lambda x: isinstance(x, int) and 1 <= x <= 65535
        )

        # Valid value should work
        self.config.set("llm_server.port", 8080)
        self.assertEqual(self.config.get("llm_server.port"), 8080)

        # Invalid value should raise
        with self.assertRaises(ValueError):
            self.config.set("llm_server.port", 99999)

    def test_validate_all(self):
        """Test validating entire configuration"""
        self.config.add_validator("llm_server.port", lambda x: 1 <= x <= 65535)
        self.config.add_validator("llm_server.temperature", lambda x: 0 <= x <= 1)

        results = self.config.validate()
        self.assertTrue(results["llm_server.port"])
        self.assertTrue(results["llm_server.temperature"])

    # Utility method tests

    def test_has_key(self):
        """Test checking key existence"""
        self.assertTrue(self.config.has("app.name"))
        self.assertTrue(self.config.has("llm_server.port"))
        self.assertFalse(self.config.has("nonexistent.key"))

    def test_keys(self):
        """Test getting all configuration keys"""
        keys = self.config.keys()
        self.assertIn("app.name", keys)
        self.assertIn("llm_server.host", keys)
        self.assertIn("features.settings.timeout", keys)

    def test_to_dict(self):
        """Test converting to dictionary"""
        config_dict = self.config.to_dict()
        self.assertEqual(config_dict["app"]["name"], "Test App")
        self.assertEqual(config_dict["llm_server"]["port"], 9090)

    # Property tests

    def test_properties(self):
        """Test configuration properties"""
        self.assertEqual(self.config.config_file, self.temp_file.name)
        self.assertEqual(self.config.app_name, "Test App")
        self.assertTrue(self.config.debug_mode)

    # Watch tests

    def test_watch_changes(self):
        """Test watching for configuration changes"""
        changes = []

        def on_change():
            changes.append("changed")

        self.config.watch(on_change)

        self.config.set("app.name", "Changed App")
        self.assertEqual(len(changes), 1)

        self.config.update_section("app", {"version": "3.0.0"})
        self.assertEqual(len(changes), 2)

    # Export tests

    def test_export_json(self):
        """Test exporting configuration"""
        export_file = tempfile.NamedTemporaryFile(suffix='.json', delete=False)
        export_file.close()

        try:
            self.config.export(export_file.name, ConfigFormat.JSON)

            with open(export_file.name, 'r') as f:
                exported = json.load(f)

            self.assertEqual(exported["app"]["name"], "Test App")
            self.assertEqual(exported["llm_server"]["port"], 9090)
        finally:
            Path(export_file.name).unlink(missing_ok=True)


class TestConfigConvenienceFunctions(unittest.TestCase):
    """Test convenience functions"""

    def test_load_config(self):
        """Test load_config function"""
        # Create temp config
        temp_file = tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.json',
            delete=False
        )
        json.dump({"app": {"name": "Loaded App"}}, temp_file)
        temp_file.close()

        try:
            config = load_config(temp_file.name)
            self.assertEqual(config.get("app.name"), "Loaded App")
        finally:
            Path(temp_file.name).unlink(missing_ok=True)

    def test_get_default_config(self):
        """Test getting default configuration"""
        defaults = get_default_config()

        self.assertIn("app", defaults)
        self.assertIn("llm_server", defaults)
        self.assertIn("logging", defaults)
        self.assertIn("ui", defaults)

        self.assertEqual(defaults["app"]["name"], "CLI Application")
        self.assertEqual(defaults["llm_server"]["port"], 8080)

    def test_create_config(self):
        """Test creating new configuration file"""
        temp_file = tempfile.NamedTemporaryFile(suffix='.json', delete=False)
        temp_file.close()

        try:
            create_config(temp_file.name, {
                "app": {"name": "Created App"},
                "custom": {"field": "value"}
            })

            with open(temp_file.name, 'r') as f:
                created = json.load(f)

            # Should have custom values
            self.assertEqual(created["app"]["name"], "Created App")
            self.assertEqual(created["custom"]["field"], "value")

            # Should still have defaults
            self.assertIn("llm_server", created)
            self.assertEqual(created["llm_server"]["port"], 8080)
        finally:
            Path(temp_file.name).unlink(missing_ok=True)


class TestConfigValue(unittest.TestCase):
    """Test ConfigValue dataclass"""

    def test_config_value_creation(self):
        """Test creating ConfigValue instances"""
        value = ConfigValue(
            key="app.port",
            value=8080,
            default=3000,
            description="Application port",
            validator=lambda x: 1 <= x <= 65535
        )

        self.assertEqual(value.key, "app.port")
        self.assertEqual(value.value, 8080)
        self.assertEqual(value.default, 3000)
        self.assertTrue(value.validate())

    def test_config_value_validation(self):
        """Test ConfigValue validation"""
        value = ConfigValue(
            key="temperature",
            value=0.7,
            validator=lambda x: 0 <= x <= 1
        )
        self.assertTrue(value.validate())

        value.value = 1.5
        self.assertFalse(value.validate())


def run_tests(verbose=True):
    """Run all configuration tests"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestConfigManager))
    suite.addTests(loader.loadTestsFromTestCase(TestConfigConvenienceFunctions))
    suite.addTests(loader.loadTestsFromTestCase(TestConfigValue))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2 if verbose else 1)
    result = runner.run(suite)

    return result.wasSuccessful()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test config_manager library")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("-q", "--quiet", action="store_true", help="Minimal output")
    args = parser.parse_args()

    success = run_tests(verbose=not args.quiet)
    sys.exit(0 if success else 1)