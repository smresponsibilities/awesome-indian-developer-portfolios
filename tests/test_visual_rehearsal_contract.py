import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class VisualIsolationContract(unittest.TestCase):
    def test_namespace_and_browser_guards(self):
        script = (ROOT / "scripts/portfolio_visual_rehearsal.py").read_text()
        workflow = (ROOT / ".github/workflows/portfolio-visual-rehearsal.yml").read_text()
        for required in ("socket.if_nameindex()", "current_namespace == host_namespace",
                         "os.geteuid() == 0", 'interfaces != {"lo"}',
                         "chromium_sandbox=True", "java_script_enabled=False",
                         "accept_downloads=False", 'route.abort()', 'service_workers="block"'):
            self.assertIn(required, script)
        for required in ("sudo unshare --net", 'runuser -u "$1"', "env -i", "HOST_NET_NAMESPACE",
                         "visual-home", "persist-credentials: false"):
            self.assertIn(required, workflow)
        self.assertNotIn("--no-sandbox", script + workflow)
        self.assertNotIn('/sys/class/net', script)


if __name__ == "__main__":
    unittest.main()
