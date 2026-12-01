from pathlib import Path


class JediAnalysisError(Exception):
    pass


def used_callables(
    sources, positions, callables, used_names, implicit_names, log
):
    try:
        import jedi
    except ModuleNotFoundError as err:
        if err.name != "jedi":
            raise
        raise JediAnalysisError(
            "Jedi analysis requires the optional dependency: "
            "install vulture[jedi]."
        ) from err

    scripts = []
    paths = []
    for index, (filename, code) in enumerate(sources):
        if filename == Path():
            path = Path.cwd() / f"__vulture_virtual_{index}.py"
        else:
            path = filename.resolve()
        script = jedi.Script(code, path=path)
        errors = script.get_syntax_errors()
        if errors:
            raise JediAnalysisError(
                f"Jedi could not parse {filename}: {errors[0].message}"
            )
        scripts.append(script)
        paths.append(path)

    definitions = {}
    for item in callables:
        index, line = positions[id(item)]
        definitions.setdefault((paths[index], line, item.name), []).append(
            item
        )

    names = {item.name for item in callables}
    seen = set()
    unresolved = set(implicit_names)
    used = set()
    for script in scripts:
        for reference in script.get_names(
            all_scopes=True, definitions=False, references=True
        ):
            if reference.name not in names:
                continue
            seen.add(reference.name)
            targets = script.goto(
                reference.line, reference.column, follow_imports=True
            )
            if not targets:
                unresolved.add(reference.name)
                log(f'Jedi could not resolve reference "{reference.name}"')
            for target in targets:
                if target.module_path is not None:
                    key = (target.module_path, target.line, target.name)
                    used.update(definitions.get(key, ()))

    unresolved.update((names & used_names) - seen)
    used.update(item for item in callables if item.name in unresolved)
    return used
