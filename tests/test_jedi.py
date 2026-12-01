import subprocess
import sys

from vulture import Vulture
from vulture.utils import ExitCode

from . import REPO, check


def test_jedi_distinguishes_functions_and_methods():
    v = Vulture(jedi=True)
    v.scan(
        """\
class Example:
    def run(self):
        pass

def run():
    pass

callback = run
"""
    )
    check(v.unused_funcs, [])
    check(v.unused_methods, ["run"])


def test_jedi_preserves_unresolved_and_dynamic_uses():
    v = Vulture(jedi=True)
    v.scan(
        """\
class Example:
    def run(self):
        pass

def dynamically_used():
    pass

unknown.run()
getattr(unknown, "dynamically_used")
"""
    )
    check(v.unused_funcs, [])
    check(v.unused_methods, [])


def test_jedi_finds_cross_module_callback_and_respects_excludes(tmp_path):
    source = tmp_path / "source.py"
    use = tmp_path / "use.py"
    source.write_text("def callback():\n    pass\n", encoding="utf-8")
    use.write_text(
        "import source\nvalue = source.callback\n", encoding="utf-8"
    )

    v = Vulture(jedi=True)
    v.scavenge([tmp_path])
    check(v.unused_funcs, [])

    v = Vulture(jedi=True)
    v.scavenge([tmp_path], exclude=["use.py"])
    check(v.unused_funcs, ["callback"])


def test_jedi_rechecks_after_scanning_more_code():
    v = Vulture(jedi=True)
    v.scan("def run():\n    pass\n")
    check(v.unused_funcs, ["run"])
    v.scan("unknown.run()\n")
    check(v.unused_funcs, [])


def test_jedi_handles_decorated_and_async_functions():
    v = Vulture(jedi=True)
    v.scan(
        """\
def decorator(f):
    return f

@decorator
async def used():
    pass

@decorator
async def unused():
    pass

callback = used
"""
    )
    check(v.unused_funcs, ["unused"])


def test_jedi_preserves_whitelist_references(tmp_path):
    source = tmp_path / "source.py"
    whitelist = tmp_path / "whitelist.py"
    source.write_text("def run():\n    pass\n", encoding="utf-8")
    whitelist.write_text("_.run\n", encoding="utf-8")
    v = Vulture(jedi=True)
    v.scavenge([source, whitelist])
    check(v.unused_funcs, [])


def test_jedi_cli(tmp_path):
    source = tmp_path / "example.py"
    source.write_text(
        "class Example:\n    def run(self): pass\ndef run(): pass\nrun()\n",
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, "-m", "vulture", "--jedi", str(source)],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == ExitCode.DeadCode
    assert "unused method 'run'" in result.stdout
    assert "unused function 'run'" not in result.stdout


def test_jedi_missing_dependency_is_reported(tmp_path):
    source = tmp_path / "example.py"
    source.write_text("def run(): pass\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-S", "-m", "vulture", "--jedi", str(source)],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == ExitCode.InvalidInput
    assert "install vulture[jedi]" in result.stderr
