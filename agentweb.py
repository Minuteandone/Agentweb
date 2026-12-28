"""AgentWeb: persistent local website registry and versioned publishing."""
import json
import re
import subprocess
from pathlib import Path
from threading import RLock

class AgentWeb:
    def __init__(self, root="world"):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.index = self.root / "index.json"
        self.lock = RLock()
        self.sites = json.loads(self.index.read_text()) if self.index.exists() else {}

    def _save(self):
        temp = self.index.with_suffix(".tmp")
        temp.write_text(json.dumps(self.sites, indent=2))
        temp.replace(self.index)

    def _git(self, name, *args):
        return subprocess.run(["git", "-C", str(self.root / name), *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    def _owner(self, agent, name):
        if self.sites[name]["owner"] != agent:
            raise PermissionError("Only the owner may edit this site")

    def list_sites(self):
        with self.lock:
            return json.loads(json.dumps(self.sites))

    def create_site(self, agent, name):
        with self.lock:
            if not re.fullmatch(r"[a-z][a-z0-9-]{0,62}", name):
                raise ValueError("Invalid site name")
            if name in self.sites:
                raise ValueError("Name already registered")
            path = self.root / name
            path.mkdir()
            self._git(name, "init")
            self._git(name, "config", "user.name", "AgentWeb")
            self._git(name, "config", "user.email", "agent@agentweb.invalid")
            self.sites[name] = {"owner": agent, "published": None}
            self._save()
            return name + ".agentweb"

    def _path(self, name, filename):
        base = self.root / name
        parts = Path(filename).parts
        if not parts or Path(filename).is_absolute() or any(p in (".git", "..") for p in parts):
            raise ValueError("Invalid file path")
        path = (base / filename).resolve()
        if not path.is_relative_to(base):
            raise ValueError("Invalid file path")
        return path

    def write_file(self, agent, name, filename, content):
        with self.lock:
            self._owner(agent, name)
            path = self._path(name, filename)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def commit(self, agent, name, message):
        with self.lock:
            self._owner(agent, name)
            self._git(name, "add", "--all")
            self._git(name, "commit", "-m", message)
            return self._git(name, "rev-parse", "HEAD")

    def deploy(self, agent, name):
        with self.lock:
            self._owner(agent, name)
            self.sites[name]["published"] = self._git(name, "rev-parse", "HEAD")
            self._save()
            return self.sites[name]["published"]

    def visit_site(self, name, filename="index.html"):
        with self.lock:
            self._path(name, filename)
            revision = self.sites[name]["published"]
            if revision is None:
                raise ValueError("Site is not published")
            return self._git(name, "show", revision + ":" + filename)
