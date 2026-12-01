from vulture import Vulture

from . import check


def test_jedi_distinguishes_functions_and_methods():
    v = Vulture()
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
    v = Vulture()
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

    v = Vulture()
    v.scavenge([tmp_path])
    check(v.unused_funcs, [])

    v = Vulture()
    v.scavenge([tmp_path], exclude=["use.py"])
    check(v.unused_funcs, ["callback"])


