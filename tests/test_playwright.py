"""Offline remote-browser configuration contracts; no daemon or network needed."""
from pathlib import Path
import re
import unittest

from compose_config import compose_config


ROOT = Path(__file__).resolve().parents[1]


class PlaywrightConfigurationTests(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    cls.server_project = compose_config("playwright-compose.yml")
    cls.client_project = compose_config("docker-compose.yml")
    cls.server = cls.server_project["services"]["playwright"]
    cls.client = cls.client_project["services"]["app"]

  def test_image_server_and_client_versions_match(self):
    npm = (ROOT / "Dockerfile/npm.Dockerfile").read_text()
    image_version = re.match(r"mcr\.microsoft\.com/playwright:v(\d+\.\d+\.\d+)-noble", self.server["image"]).group(1)
    self.assertIn("playwright@" + image_version, self.server["command"])
    self.assertIn("@playwright/test@" + image_version, npm)
    self.assertIn("PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install --save-exact", npm)
    self.assertEqual(self.server["environment"]["PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD"], "1")

  def test_development_images_do_not_install_browsers(self):
    for name in ("base", "npm"):
      with self.subTest(image=name):
        content = (ROOT / f"Dockerfile/{name}.Dockerfile").read_text()
        self.assertNotRegex(content, r"playwright\s+install(?:-deps)?\b")
    self.assertTrue((ROOT / "Dockerfile/npm.Dockerfile").read_text().startswith(
      "ARG BASE_IMAGE=base:latest\nFROM ${BASE_IMAGE}\n"))
    base = (ROOT / "Dockerfile/base.Dockerfile").read_text()
    self.assertIn("FROM ubuntu:24.04", base)
    self.assertNotIn("mcr.microsoft.com/playwright", base)

  def test_server_is_private_and_non_root(self):
    self.assertEqual(self.server["user"], "pwuser")
    self.assertEqual(self.server["working_dir"], "/home/pwuser")
    self.assertTrue(self.server["init"])
    self.assertEqual(int(self.server["shm_size"]), 1024**3)
    for option in ("ports", "privileged", "cap_add", "ipc"):
      self.assertFalse(self.server.get(option), option)
    mount, = self.server["volumes"]
    self.assertEqual(mount["type"], "bind")
    self.assertEqual(Path(mount["source"]), ROOT / "scripts/playwright-healthcheck.cjs")
    self.assertEqual(mount["target"], "/opt/playwright-healthcheck.cjs")
    self.assertTrue(mount["read_only"])
    self.assertIs(mount["bind"]["create_host_path"], False)

  def test_independent_clients_use_the_owned_shared_network(self):
    self.assertEqual(self.server_project["name"], "development-playwright")
    owned = self.server_project["networks"]["development"]
    external = self.client_project["networks"]["development"]
    self.assertEqual(owned["name"], "development")
    self.assertEqual(owned["driver"], "bridge")
    self.assertFalse(owned.get("external"))
    self.assertTrue(external["external"])
    self.assertEqual(external["name"], owned["name"])
    for service in (self.server, self.client):
      self.assertIn("development", service["networks"])
    self.assertEqual(self.client["environment"]["PW_TEST_CONNECT_WS_ENDPOINT"], "ws://playwright:3000/")
    self.assertEqual(self.client["image"], "git.l.an/dev/npm:latest")

  def test_healthcheck_has_bounded_timing_and_no_package_download(self):
    check = self.server["healthcheck"]
    self.assertEqual(check["test"], ["CMD", "node", "/opt/playwright-healthcheck.cjs"])
    for key, expected in {"interval": "5s", "timeout": "3s", "start_period": "45s", "retries": 12}.items():
      self.assertEqual(check[key], expected, key)
    probe = (ROOT / "scripts/playwright-healthcheck.cjs").read_text()
    self.assertNotIn("npx", probe)
    self.assertIn("process.exitCode = 1", probe)


if __name__ == "__main__":
  unittest.main()
