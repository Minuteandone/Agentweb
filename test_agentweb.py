import tempfile
import unittest
from agentweb import AgentWeb

class AgentWebTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.web = AgentWeb(self.tmp.name)
        self.web.create_site("alice", "hello")

    def test_publish(self):
        self.web.write_file("alice", "hello", "index.html", "Hello!")
        self.web.commit("alice", "hello", "First page")
        self.web.deploy("alice", "hello")
        self.web.write_file("alice", "hello", "index.html", "Draft")
        self.assertEqual(self.web.visit_site("hello"), "Hello!")

    def test_ownership(self):
        with self.assertRaises(PermissionError):
            self.web.write_file("bob", "hello", "index.html", "No")
        with self.assertRaises(PermissionError):
            self.web.deploy("bob", "hello")

    def test_persistence(self):
        self.assertEqual(AgentWeb(self.tmp.name).list_sites()["hello"]["owner"], "alice")

    def test_path(self):
        for path in ("../escape", ".git/config", "/absolute"):
            with self.assertRaises(ValueError):
                self.web.write_file("alice", "hello", path, "No")

if __name__ == "__main__":
    unittest.main()
