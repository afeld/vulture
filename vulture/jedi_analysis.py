from pathlib import Path

import jedi


def used_items(sources, positions, items, implicit_names, log, used_names):
    scripts = []
    paths = []
    for index, (filename, code) in enumerate(sources):
        if filename == Path():
            path = Path.cwd() / f"__vulture_virtual_{index}.py"
        else:
            path = filename.resolve()
        script = jedi.Script(code, path=path)
        scripts.append(script)
        paths.append(path)

    definitions = {}
    scopes = {}
    for item in items:
        index, line = positions[id(item)]
        definitions.setdefault((paths[index], line, item.name), []).append(
            item
        )
    for script, path in zip(scripts, paths, strict=True):
        for definition in script.get_names(
            all_scopes=True, definitions=True, references=False
        ):
            key = (path, definition.line, definition.name)
            if key in definitions:
                scopes[key] = definition.full_name

    names = {item.name for item in items}
    unresolved = set(implicit_names)
    seen = set()
    used = set()
    used_scopes = set()
    for script in scripts:
        for reference in script.get_names(
            all_scopes=True, definitions=False, references=True
        ):
            if reference.name not in names:
                continue
            seen.add(reference.name)
            local_targets = script.goto(
                reference.line, reference.column, follow_imports=False
            )
            targets = script.goto(
                reference.line, reference.column, follow_imports=True
            )
            if not local_targets and not targets:
                unresolved.add(reference.name)
                log(f'Jedi could not resolve reference "{reference.name}"')
            found_definition = False
            for target in {*local_targets, *targets}:
                if target.module_path is not None:
                    key = (target.module_path, target.line, target.name)
                    matches = definitions.get(key, ())
                    if matches:
                        found_definition = True
                        used.update(matches)
                        if target.full_name:
                            used_scopes.add((target.module_path, target.full_name))
            if not found_definition:
                unresolved.add(reference.name)

    unresolved.update((names & used_names) - seen)
    for key, matching_items in definitions.items():
        if (
            any(item.typ == "variable" for item in matching_items)
            and scopes.get(key)
            and (key[0], scopes[key]) in used_scopes
        ):
            used.update(matching_items)
    if any(
        '"visit_"' in code and "getattr(self, method)" in code
        for _, code in sources
    ):
        unresolved.update(
            item.name
            for item in items
            if item.typ == "method" and item.name.startswith("visit_")
        )
    used.update(item for item in items if item.name in unresolved)
    return used
