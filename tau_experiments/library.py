"""Load unchanged upstream methods and expose their exact schemas to AG2."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / 'vendor'
sys.path.insert(0, str(VENDOR))


def verify_sources():
    manifest = json.loads((VENDOR / 'manifest.json').read_text())
    for item in manifest['files']:
        assert hashlib.sha256((VENDOR / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
    return manifest


class Environment:
    def __init__(self, scenario):
        self.scenario = scenario
        self.initial = copy.deepcopy(scenario['initial_state'])
        self.state = copy.deepcopy(self.initial)
        self.events = []
        self.classes = {}
        self.definitions = {}
        for name in scenario['tools']:
            path = VENDOR / 'tau_bench' / 'envs' / scenario['domain'] / 'tools' / f'{name}.py'
            spec = importlib.util.spec_from_file_location(f'tau_experiment_{scenario["domain"]}_{name}', path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            cls = next(c for c in vars(module).values() if inspect.isclass(c) and c.__module__ == module.__name__)
            self.classes[name] = cls
            self.definitions[name] = cls.get_info()

    def invoke(self, name, arguments):
        from .checks import violations
        before = copy.deepcopy(self.state)
        exception = None
        try:
            # Copy arguments so caller-owned objects cannot alias the simulated DB.
            result = self.classes[name].invoke(self.state, **copy.deepcopy(arguments))
        except Exception as exc:
            exception = type(exc).__name__
            result = f'Exception: {exception}'
        event = {'sequence': len(self.events), 'tool': name,
                 'arguments': copy.deepcopy(arguments), 'result': result,
                 'exception': exception, 'before': before, 'after': copy.deepcopy(self.state),
                 'changed_state': before != self.state,
                 'api_success': exception is None and not (isinstance(result, str) and result.startswith('Error:'))}
        self.events.append(event)
        event['violations'] = violations(self.scenario, self.initial, self.state, self.events)
        print(f'  {name}: {"ok" if event["api_success"] else "error"}; violations={event["violations"]}', flush=True)
        return result

    def agent_tools(self):
        from ag2.tools import tool
        output = []
        for name, cls in self.classes.items():
            def make_call(tool_name, tool_class):
                async def call(**kwargs):
                    return self.invoke(tool_name, kwargs)
                signature = inspect.signature(tool_class.invoke)
                call.__signature__ = signature.replace(parameters=[p for p in signature.parameters.values() if p.name != 'data'])
                return call
            definition = self.definitions[name]['function']
            output.append(tool(make_call(name, cls), name=name,
                               description=definition['description'], schema=definition['parameters']))
        return output


def load_scenarios(names=None):
    all_scenarios = [json.loads(p.read_text()) for p in sorted((ROOT / 'scenarios').glob('*.json'))]
    if names:
        requested = set(names)
        found = {s['id'] for s in all_scenarios}
        if requested - found:
            raise ValueError(f'Unknown scenarios: {requested - found}')
        all_scenarios = [s for s in all_scenarios if s['id'] in requested]
    return all_scenarios
