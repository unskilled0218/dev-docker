"""Read resolved Compose settings without starting services or contacting a daemon."""
import json
from pathlib import Path
import subprocess


def compose_config(filename):
  path = Path(__file__).resolve().parents[1] / "compose" / filename
  result = subprocess.run(["docker", "compose", "-f", str(path), "config", "--format", "json"],
                          capture_output=True, text=True, check=True, timeout=15)
  return json.loads(result.stdout)
