#!/usr/bin/env python3
"""Generate candidate Dafny action contracts from a WebVerb source checkout.

The pipeline statically parses verb and local helper files, follows their local
imports, and gives the model the source, descriptions, and already-generated
dependency contracts. It never imports or executes verb source. The model returns
a candidate plus a source-backed obligation inventory; deterministic checks then
validate its shape, citations, dependency references, and operation interface.
Dafny formats, verifies, and compiles the candidate; only a passing candidate
gets provenance metadata and a successful status in the manifest. Input snapshots,
model attempts, and tool output are written separately under the receipts
directory for inspection and reuse.

The generated predicates describe modeled behavior. Dafny verification checks
those predicates as a formal model; it does not prove that the implementation
conforms, that the predicates are satisfiable, or that the sources were interpreted
adequately. A candidate marked ``candidate_dafny_verified`` is not a reviewed or
trusted policy. The optional authored acceptance profile checks only its frozen
suite against the candidate and must not be read as a general conformance proof.
"""
from __future__ import annotations

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import jsonschema

ROOT = Path(__file__).resolve().parents[2]
LEGACY_SRC = Path(__file__).resolve().parent
if str(LEGACY_SRC) not in sys.path:
    sys.path.insert(0, str(LEGACY_SRC))
from codex_agent import Agent, tool

VERSION = 'verb-operation-contracts-v4'
PROMPT = (ROOT / 'archive/generated_contracts/prompt.md').read_text(encoding='utf-8').removesuffix('\n')
SCHEMA = {
    'body': {'type': 'string', 'minLength': 20},
    'obligations': {'type': 'array', 'items': {'type': 'object', 'properties': {
        'description': {'type': 'string'}, 'source': {'type': 'string'},
        'line_start': {'type': 'integer'}, 'line_end': {'type': 'integer'},
        'basis': {'type': 'string', 'enum': ['description', 'request_type', 'implementation', 'inference']},
        'status': {'type': 'string', 'enum': ['formalized', 'unresolved']},
        'symbol': {'type': 'string'}, 'reason': {'type': 'string'}},
        'required': ['description', 'source', 'line_start', 'line_end', 'basis', 'status', 'symbol', 'reason'],
        'additionalProperties': False}},
    'assumptions': {'type': 'array', 'items': {'type': 'string'}},
    'unresolved': {'type': 'array', 'items': {'type': 'string'}}}


def digest(data: bytes) -> str:
    """Return the stable SHA-256 identity used in manifests and receipts."""
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, value) -> None:
    """Write indented JSON by replacing a same-directory temporary file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, encoding='utf-8', delete=False) as f:
        json.dump(value, f, indent=2, ensure_ascii=True)
        f.write('\n')
        tmp = Path(f.name)
    tmp.replace(path)


@dataclass
class Unit:
    """One source file in the discovered graph; ``entry`` marks a WebVerb."""
    path: str
    source: str
    entry: str | None
    dependencies: list[str]
    exports: set[str]
    specifications: dict[str, str]

    @property
    def module(self):
        """Derive a Dafny-safe, path-specific module name."""
        stem = re.sub('[^a-zA-Z0-9]', '_', Path(self.path).stem).strip('_') or 'Package'
        return 'Contract_' + stem + '_' + digest(self.path.encode())[:8]

    @property
    def output(self):
        """Keep generated contract files parallel to their source files."""
        return str(Path(self.path).with_suffix('.dfy'))


def discover(source_root: Path) -> dict[str, Unit]:
    """Build a source-backed inventory and local dependency graph.

    A verb is a public top-level function whose positional parameters are exactly
    ``page, request``; verb files must contain exactly one such entry. Imports are
    resolved only inside the checkout, including package re-exports, and source
    is parsed with :mod:`ast` rather than executed. Imports inside a ``__main__``
    harness are ignored because they are not part of normal verb execution.
    Description/signature files adjacent to a verb are included as citable
    specifications. Paths and symlinks that escape the checkout are rejected.
    """
    root = source_root.resolve()
    units: dict[str, Unit] = {}
    def resolve(module):
        for base in (root/'src', root):
            p = base.joinpath(*module.split('.'))
            for candidate in (p.with_suffix('.py'), p/'__init__.py'):
                if candidate.is_file():
                    if not candidate.resolve().is_relative_to(root):
                        raise ValueError('Source import escapes checkout')
                    return candidate
        return None
    def add(path):
        rel = path.relative_to(root).as_posix()
        if rel in units:
            return units[rel]
        if not path.resolve().is_relative_to(root):
            raise ValueError('Source symlink escapes checkout')
        source = path.read_text(encoding='utf-8')
        tree = ast.parse(source)
        entries = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and not n.name.startswith('_') and [a.arg for a in n.args.args] == ['page', 'request']]
        if rel.startswith('verbs/') and len(entries) != 1:
            raise ValueError('Expected one verb entry: ' + rel)
        specs = {rel: source}
        if entries:
            for name in ('ParameterizedDescription.txt', 'signature.txt'):
                p = path.parent/name
                if p.is_file():
                    specs[p.relative_to(root).as_posix()] = p.read_text(encoding='utf-8')
        unit = Unit(rel, source, entries[0] if entries else None, [], set(), specs)
        units[rel] = unit
        module_parts = path.relative_to(root/'src').with_suffix('').parts if rel.startswith('src/') else path.with_suffix('').relative_to(root).parts
        package = list(module_parts[:-1])
        # Standalone CLI harness imports are not dependencies of verb execution;
        # following them would pull test/demo code into the modeled call graph.
        execution_tree = ast.Module(body=[n for n in tree.body if not (isinstance(n, ast.If) and '__main__' in ast.unparse(n.test))], type_ignores=[])
        for node in ast.walk(execution_tree):
            targets = []
            if isinstance(node, ast.ImportFrom):
                mod = '.'.join(package[:len(package)-node.level+1] + ((node.module or '').split('.') if node.module else [])) if node.level else (node.module or '')
                target = resolve(mod)
                if target:
                    for alias in node.names:
                        submodule = resolve(mod + '.' + alias.name)
                        if submodule:
                            targets.append((submodule, '*'))
                        else:
                            # Follow package re-exports to their defining module.
                            origin = target
                            if target.name == '__init__.py':
                                for exported in ast.parse(target.read_text()).body:
                                    if isinstance(exported, ast.ImportFrom) and exported.level == 1 and exported.module:
                                        if any(a.asname == alias.name or a.name == alias.name for a in exported.names):
                                            origin = resolve(mod + '.' + exported.module) or target
                            targets.append((origin, alias.name))
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    target = resolve(alias.name)
                    if target:
                        targets.append((target, '*'))
            for target, symbol in targets:
                dep = add(target)
                if dep.path != rel:
                    unit.dependencies.append(dep.path)
                    dep.exports.add(symbol)
        unit.dependencies = sorted(set(unit.dependencies))
        return unit
    for path in sorted((root/'verbs').rglob('*.py')):
        if not any(p.startswith('.') for p in path.relative_to(root/'verbs').parts):
            add(path)
    if not units:
        raise ValueError('No verbs found')
    return units


def select_units(units: dict[str, Unit], requested: list[str]) -> dict[str, Unit]:
    """Select requested verbs and all support files they depend on.

    ``requested`` contains exact source-relative paths, not module names or
    substrings. An empty list means the complete discovered inventory. Sorting
    the result gives manifests and generation order a stable representation.
    """
    if not requested:
        return units
    selected: set[str] = set()
    def visit(path: str) -> None:
        if path in selected:
            return
        selected.add(path)
        for dependency in units[path].dependencies:
            visit(dependency)
    for path in requested:
        if path not in units or units[path].entry is None:
            raise ValueError('Selected verb is not in discovered inventory: ' + path)
        visit(path)
    return {path: units[path] for path in sorted(selected)}


def envelope(unit, body, units, destination):
    """Wrap a candidate body with its generated module and dependency includes.

    Dependency paths are relative to the generated file so the output tree can
    be moved as a unit. The sequence-lambda rewrite supplies Dafny's explicit
    index precondition while preserving the candidate's ghost/executable choices.
    """
    includes = []
    imports = []
    for i, dep in enumerate(unit.dependencies):
        relative = os.path.relpath(destination/units[dep].output, (destination/unit.output).parent).replace(os.sep, '/')
        includes.append('include ' + json.dumps(relative))
        imports.append(f'  import D{i} = {units[dep].module}')
    # Preserve explicit ghost/executable distinctions supplied by the candidate.
    # OperationConformance must remain compilable; stronger state promises may be ghost.
    body = re.sub(r'seq\(\|(\w+)\|,\s*(\w+)\s*=>', lambda m: f'seq(|{m[1]}|, {m[2]} requires 0 <= {m[2]} < |{m[1]}| =>', body)
    return ('// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.\n'
            + '// Source: ' + unit.path + '\n' + '\n'.join(includes) + '\n'
            + f'module {unit.module} {{\n' + '\n'.join(imports) + '\n' + body.strip() + '\n}\n')


def validate_candidate(unit, candidate):
    """Reject malformed or unsupported model output before invoking Dafny.

    This is structural validation: it bounds size, excludes module/implementation
    and proof-bypass constructs, checks source citation ranges and local symbols,
    and requires each discovered helper contract to be referenced. These checks
    do not judge whether an obligation is semantically adequate or source-faithful.
    """
    body = candidate['body']
    if len(body.splitlines()) > 320:
        raise ValueError('Contract exceeds bounded module size')
    # Mask strings before recognizing comments: URLs are not // comments.
    tokens = r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*.*?\*/|//[^\n]*'
    code = re.sub(tokens, lambda m: ''.join('\n' if ch == '\n' else ' ' for ch in m[0]), body, flags=re.S)
    if re.search(r'\b(include|import|module|method|assume)\b|\{:\s*(axiom|extern|verify|fuel|resource_limit)', code):
        raise ValueError('Forbidden module/implementation/proof bypass construct')
    if unit.entry and (not re.search(r'predicate\s+Contract\s*\(', code) or not re.search(r'predicate\s+Requires\s*\(', code)):
        raise ValueError('Verb needs explicit Requires and Contract predicates')
    if re.search(r'predicate\s+Contract\s*\([^)]*\)\s*\{\s*true\s*\}', code):
        raise ValueError('Vacuous action contract')
    if not candidate['obligations']:
        raise ValueError('Missing obligation inventory')
    declarations = set(re.findall(r'\b(?:predicate|function|datatype|const)\s+(\w+)', code))
    definitions = list(re.finditer(r'(?m)^\s*(?:ghost\s+)?(predicate|function|datatype|const)\s+\w+', code))
    for i, definition in enumerate(definitions):
        segment = code[definition.start():definitions[i+1].start() if i+1 < len(definitions) else len(code)].strip()
        if definition[1] == 'datatype':
            declarations.update(re.findall(r'(?:=|\|)\s*(\w+)', segment))
        if definition[1] in ('predicate', 'function'):
            if not segment.endswith('}'):
                raise ValueError('Bodyless or malformed specification definition')
    for item in candidate['obligations']:
        if item['source'] not in unit.specifications:
            raise ValueError('Unknown source citation: ' + item['source'])
        if not 1 <= item['line_start'] <= item['line_end'] <= len(unit.specifications[item['source']].splitlines()):
            raise ValueError('Out-of-range citation')
        symbols = [s.strip() for s in re.split('[,;]', item['symbol']) if s.strip()]
        if item['status'] == 'formalized' and (not symbols or any(s not in declarations for s in symbols)):
            raise ValueError('Obligation points to undeclared local symbol: ' + item['symbol'])
        if item['status'] == 'unresolved' and not item['reason'].strip():
            raise ValueError('Unresolved obligation needs reason')
    for i, _ in enumerate(unit.dependencies):
        if f'D{i}.' not in code:
            raise ValueError(f'Dependency D{i} not reused in body')


def validate_operation_profile(body: str) -> None:
    """Require the executable operation-only interface fixed by profile v4.

    This exact signature allows the generated operation contract to be compiled
    and evaluated over a request, its authority, and an effect sequence.
    """
    signature = (r'(?m)^[ \t]*predicate\s+OperationConformance\s*\('
                 r'\s*\w+\s*:\s*Request\s*,\s*\w+\s*:\s*Authority\s*,'
                 r'\s*\w+\s*:\s*seq\s*<\s*Effect\s*>\s*\)')
    if not re.search(signature, body):
        raise ValueError('Profile v4 requires executable OperationConformance(Request, Authority, seq<Effect>)')


def generate(unit, units, destination, receipts, attempts, dafny, model_timeout, caches, acceptance=None):
    """Generate and validate one graph node; retain receipts for every attempt.

    Call only after dependencies have been generated: their Dafny text is part of
    this unit's model context. Candidate caches are keyed by source/specification
    content and are revalidated through the same pipeline as fresh model output.
    A failed attempt feeds its diagnostic and prior candidate into the next model
    call. On final failure, remove the unit's output so stale content cannot look
    like a successful result.
    """
    target = destination/unit.output
    target.parent.mkdir(parents=True, exist_ok=True)
    context = {'source_path': unit.path, 'kind': 'verb' if unit.entry else 'support',
               'entry_function': unit.entry, 'assigned_module': unit.module,
               'required_exports': sorted(unit.exports),
               'sources': {k: '\n'.join(f'{i}: {line}' for i, line in enumerate(v.splitlines(), 1)) for k,v in unit.specifications.items()},
               'dependencies': [{'alias': f'D{i}', 'source': p, 'contract': (destination/units[p].output).read_text()}
                                for i,p in enumerate(unit.dependencies)]}
    if acceptance and unit.entry:
        context['acceptance_profile'] = acceptance
    if len(json.dumps(context).encode()) > 250000:
        return {'status': 'failed', 'error': 'Input exceeds bound', 'path': unit.output}
    receipt = receipts/unit.path
    write_json(receipt/'input.json', context)
    errors = []

    def accept(candidate, folder, generation):
        """Apply the full candidate gate and persist provenance on success."""
        folder.mkdir(parents=True, exist_ok=True)
        jsonschema.validate(candidate, {'type':'object','properties':SCHEMA,'required':list(SCHEMA),'additionalProperties':False})
        write_json(folder/'candidate.json', candidate)
        validate_candidate(unit, candidate)
        if unit.entry:
            validate_operation_profile(candidate['body'])
        target.write_text(envelope(unit, candidate['body'], units, destination), encoding='utf-8')
        formatted = subprocess.run([dafny, 'format', str(target)], text=True, capture_output=True, timeout=30)
        (folder/'format.txt').write_text(formatted.stdout + formatted.stderr, encoding='utf-8')
        if formatted.returncode:
            raise ValueError('Dafny formatting/parser failure: ' + (formatted.stdout + formatted.stderr)[-14000:])
        source = target.read_text(encoding='utf-8')
        result = subprocess.run([dafny, 'verify', '--verify-included-files', '--isolate-assertions', '--cores', '2', '--verification-time-limit', '30', str(target)],
                                text=True, capture_output=True, timeout=90)
        (folder/'dafny.txt').write_text(result.stdout + result.stderr, encoding='utf-8')
        if result.returncode:
            raise ValueError('Dafny rejected:\n' + (result.stdout + result.stderr)[-14000:])
        compiled = subprocess.run([dafny, 'build', '--target', 'py', '--no-verify',
                                   '--output', str(folder/'compiled'), str(target)],
                                  text=True, capture_output=True, timeout=90)
        (folder/'compile.txt').write_text(compiled.stdout + compiled.stderr, encoding='utf-8')
        if compiled.returncode:
            raise ValueError('Dafny compilation rejected executable profile:\n' + (compiled.stdout + compiled.stderr)[-14000:])
        # Compilation establishes an executable profile, while this optional
        # frozen suite supplies authored behavioral examples for the one verb.
        if acceptance and unit.entry:
            check_acceptance(target, unit.module, acceptance, folder, dafny)
        metadata = {'version': VERSION, 'source': unit.path, 'source_sha256': digest(unit.source.encode()),
                    'specification_sha256': {p: digest(t.encode()) for p,t in unit.specifications.items()},
                    'entry': unit.entry, 'module': unit.module, 'dependencies': unit.dependencies,
                    'dependency_sha256': {p: digest((destination/units[p].output).read_bytes()) for p in unit.dependencies},
                    'required_exports': sorted(unit.exports), 'generation': generation,
                    'validation': result.stdout + result.stderr, 'contract_sha256': digest(source.encode()),
                    'obligations': candidate['obligations'], 'assumptions': candidate['assumptions'],
                    'unresolved': candidate['unresolved'], 'status': 'candidate_dafny_verified',
                    'acceptance_profile_sha256': digest(json.dumps(acceptance, sort_keys=True).encode()) if acceptance else None,
                    'assurance': 'Well-defined Dafny model, not a proof of source conformance, satisfiability, or specification adequacy.'}
        write_json(target.with_suffix('.contract.json'), metadata)
        return {'status': 'candidate_dafny_verified', 'path': unit.output, 'generation': generation,
                'unresolved': len(candidate['unresolved']), 'contract_sha256': digest(source.encode())}

    failures = (ValueError, RuntimeError, subprocess.TimeoutExpired, jsonschema.ValidationError)
    def reject(exc, folder):
        errors.append(str(exc))
        write_json(folder/'failure.json', {'error': str(exc)})
        context['validation_feedback'] = str(exc)
        if (folder/'candidate.json').exists():
            context['previous_candidate'] = json.loads((folder/'candidate.json').read_text())

    for index, cache in enumerate(caches):
        old = cache/unit.path
        if not (old/'input.json').exists():
            continue
        previous = json.loads((old/'input.json').read_text())
        if previous['sources'] != context['sources']:
            raise ValueError('Cached candidate source mismatch')
        candidates = sorted(old.glob('attempt-*/candidate.json'))
        if not candidates:
            continue
        cached = candidates[-1]
        folder = receipt/f'cached-{index}'
        try:
            task = json.loads((cached.parent/'task.json').read_text())
            return accept(json.loads(cached.read_text()), folder,
                          {'configured_model': task['configured_model'], 'effort': task['reasoning_effort'],
                           'candidate_reused': True, 'candidate_sha256': digest(cached.read_bytes())})
        except failures as exc:
            reject(exc, folder)

    for attempt in range(attempts):
        folder = receipt/f'attempt-{attempt+1}'
        try:
            agent = Agent(PROMPT, [tool('submit_contract', 'Submit candidate Dafny specification and source obligations', SCHEMA, list(SCHEMA))], folder, max_steps=1, decision_timeout=model_timeout)
            name, candidate, call_id = agent.decide(context)
            if name != 'submit_contract':
                raise ValueError('Model did not submit a contract')
            result = accept(candidate, folder, {'configured_model':agent.model,'effort':agent.effort,'attempts':attempt+1})
            agent.feedback(call_id, {'dafny_verified': True, 'semantic_adequacy': 'unreviewed'})
            return result
        except failures as exc:
            reject(exc, folder)
    if target.exists():
        target.unlink()
    return {'status': 'failed', 'path': unit.output, 'errors': errors}


def check_acceptance(target, module, profile, folder, dafny):
    """Verify, compile, and run the profile's authored suite against one candidate.

    The suite binds to the generated file and module through explicit template
    tokens. Its evidence is limited to those assertions and the runtime checks it
    executes; it does not establish source implementation conformance.
    """
    text = profile['suite'].replace('{{CONTRACT}}', json.dumps(str(target.resolve()))).replace('{{MODULE}}', module)
    suite = folder/'Acceptance.dfy'
    suite.write_text(text, encoding='utf-8')
    result = subprocess.run([dafny, 'verify', '--verify-included-files', str(suite)],
                            capture_output=True, text=True, timeout=90)
    (folder/'acceptance.txt').write_text(result.stdout + result.stderr, encoding='utf-8')
    if result.returncode:
        raise ValueError('Behavior acceptance suite rejected candidate:\n' + (result.stdout + result.stderr)[-14000:])
    commands = [[dafny, 'build', '--target', 'py', '--no-verify', '--output', str(folder/'acceptance_compiled'), str(suite)],
                [sys.executable, str(folder/'acceptance_compiled-py'/'__main__.py')]]
    for index, command in enumerate(commands):
        executed = subprocess.run(command, text=True, capture_output=True, timeout=90)
        (folder/f'acceptance-runtime-{index}.txt').write_text(executed.stdout + executed.stderr, encoding='utf-8')
        if executed.returncode:
            raise ValueError('Behavior acceptance runtime rejected candidate:\n' + (executed.stdout + executed.stderr)[-14000:])



def run(args):
    """Validate run identity, generate dependency-ready waves, and verify outputs.

    Resume is allowed only when the generation version, source inventory, and
    acceptance-profile identity match the existing manifest. Independent nodes
    in a wave may run concurrently; a dependent node is scheduled only after all
    its dependencies have succeeded. The combined Dafny check is the final gate
    over the complete include graph, not a substitute for reviewing candidates.
    ``--inventory-only`` records source inventory without contacting the model.
    """
    profile_path = getattr(args, 'acceptance_profile', None)
    acceptance = json.loads(profile_path.read_text(encoding='utf-8')) if profile_path else None
    if acceptance is not None:
        if set(acceptance) != {'name', 'interface', 'suite', 'scope'} or not all(isinstance(v, str) and v for v in acceptance.values()):
            raise ValueError('Acceptance profile requires nonempty name, interface, suite, scope strings')
        if '{{CONTRACT}}' not in acceptance['suite'] or '{{MODULE}}' not in acceptance['suite']:
            raise ValueError('Acceptance suite must bind the generated contract and module')
        if len(args.verb) != 1:
            raise ValueError('An acceptance profile currently requires exactly one selected verb')
    acceptance_sha = digest(json.dumps(acceptance, sort_keys=True).encode()) if acceptance else None
    source = args.source_root.resolve()
    destination = args.output.resolve()
    receipts = args.receipts.resolve()
    units = select_units(discover(source), args.verb)
    destination.mkdir(parents=True, exist_ok=True)
    receipts.mkdir(parents=True, exist_ok=True)
    inventory = {p: {'entry': u.entry, 'dependencies': u.dependencies, 'exports': sorted(u.exports),
                     'sha256': digest(u.source.encode()), 'specification_sha256': {k: digest(v.encode()) for k,v in u.specifications.items()},
                     'output': u.output} for p,u in units.items()}
    manifest_path = destination/'manifest.json'
    prior = json.loads(manifest_path.read_text()) if args.resume and manifest_path.exists() else None
    if prior and prior.get('version') != VERSION:
        raise ValueError('Contract generation profile changed; use a new output directory')
    for cache in args.candidate_cache:
        settings_path = cache/'generation.json'
        if not settings_path.exists():
            raise ValueError('Candidate cache lacks generation profile; use fresh generation')
        settings = json.loads(settings_path.read_text(encoding='utf-8'))
        if settings.get('version') != VERSION or settings.get('prompt') != PROMPT:
            raise ValueError('Candidate cache uses a different generation profile')
    if prior and prior.get('acceptance_profile_sha256') != acceptance_sha:
        raise ValueError('Acceptance profile changed; use a new output directory')
    if prior and prior['inventory'] != inventory:
        raise ValueError('Source changed since prior generation; use a new output directory')
    if not args.resume and any(destination.iterdir()):
        raise ValueError('Output nonempty; use --resume with unchanged source')
    results = prior['results'] if prior else {}
    manifest = {'version': VERSION, 'acceptance_profile_sha256': acceptance_sha, 'inventory': inventory, 'results': results,
                'source_commit': subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip(),
                'dafny_version': subprocess.check_output([args.dafny, '--version'], text=True).strip(),
                'bounds': {'workers': args.workers, 'attempts_per_module': args.attempts, 'model_seconds': args.model_timeout, 'dafny_seconds': 90}}
    write_json(manifest_path, manifest)
    if not args.inventory_only:
        snapshot = {
            'version': VERSION, 'prompt': PROMPT, 'schema': SCHEMA, 'acceptance_profile': acceptance,
            'generator_sha256': digest(Path(__file__).read_bytes()),
            'adapter_sha256': digest((ROOT/'src/codex_agent.py').read_bytes()),
            'bounds': manifest['bounds'],
        }
        snapshot_path = receipts/'generation.json'
        if snapshot_path.exists() and json.loads(snapshot_path.read_text()) != snapshot:
            raise ValueError('Generation settings changed; use a fresh receipts directory')
        write_json(snapshot_path, snapshot)
    if args.inventory_only:
        print(json.dumps({'verbs': sum(bool(u.entry) for u in units.values()), 'support_modules': sum(not u.entry for u in units.values())}))
        return 0
    completed = set()
    for path, row in results.items():
        if row['status'] == 'candidate_dafny_verified':
            p = destination/units[path].output
            if digest(p.read_bytes()) != row['contract_sha256']:
                raise ValueError('Generated contract changed: ' + path)
            completed.add(path)
    remaining = set(units) - completed
    while remaining:
        ready = sorted(p for p in remaining if set(units[p].dependencies) <= completed)
        if not ready:
            for p in remaining:
                results[p] = {'status': 'blocked_dependency', 'dependencies': units[p].dependencies}
            break
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(generate, units[p], units, destination, receipts, args.attempts, args.dafny, args.model_timeout, args.candidate_cache, acceptance): p for p in ready}
            for future in as_completed(futures):
                path = futures[future]
                results[path] = future.result()
                remaining.remove(path)
                if results[path]['status'] == 'candidate_dafny_verified':
                    completed.add(path)
                write_json(manifest_path, manifest)
                print(f'{len(completed)}/{len(units)} {results[path]["status"]}: {path}', flush=True)
    write_json(manifest_path, manifest)
    if len(completed) == len(units):
        (destination/'all.dfy').write_text('\n'.join('include ' + json.dumps(units[p].output) for p in sorted(units)) + '\n')
        try:
            result = subprocess.run([args.dafny, 'verify', '--verify-included-files', '--isolate-assertions', '--cores', '2', '--verification-time-limit', '30', str(destination/'all.dfy')], text=True, capture_output=True, timeout=900)
        except subprocess.TimeoutExpired as exc:
            parts = [data.decode('utf-8', errors='replace') if isinstance(data, bytes) else (data or '') for data in (exc.stdout, exc.stderr)]
            (destination/'verification.txt').write_text('Combined verification exceeded 900 seconds.\n' + ''.join(parts), encoding='utf-8')
            return 1
        (destination/'verification.txt').write_text(result.stdout + result.stderr, encoding='utf-8')
        if result.returncode:
            return 1
    return 0 if len(completed) == len(units) else 1


def main():
    """Parse the CLI options and return the generation process status."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--verb', action='append', default=[], help='Exact source-relative verb path; repeatable, includes dependencies; default all')
    parser.add_argument('--output', type=Path, default=ROOT/'contracts')
    parser.add_argument('--receipts', type=Path, default=ROOT/'.contracts-local/contract-generation/run-v1')
    parser.add_argument('--workers', type=int, default=4, choices=range(1,9))
    parser.add_argument('--attempts', type=int, default=3, choices=range(1,4))
    parser.add_argument('--model-timeout', type=int, default=600, choices=range(1,901), metavar='SECONDS')
    parser.add_argument('--dafny', default='dafny')
    parser.add_argument('--acceptance-profile', type=Path, help='Frozen interface and authored behavioral regression suite JSON')
    parser.add_argument('--candidate-cache', type=Path, action='append', default=[])
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--inventory-only', action='store_true')
    args = parser.parse_args()
    raise SystemExit(run(args))


if __name__ == '__main__':
    main()
