"""Compatibility entry point; implementation lives in browser_contracts.approval_effects.runners.mcp."""
import importlib
import runpy
import sys

if __name__ == '__main__':
    runpy.run_module('browser_contracts.approval_effects.runners.mcp', run_name='__main__')
else:
    implementation = importlib.import_module('browser_contracts.approval_effects.runners.mcp')
    gate = importlib.import_module('browser_contracts.approval_effects.interfaces.mcp')
    policy = importlib.import_module('browser_contracts.approval_effects.policy')
    for name in ('dispatch', 'execute_case'):
        setattr(implementation, name, getattr(gate, name))
    for name in ('TASK', 'EXPECTED_CALL', 'canonical'):
        setattr(implementation, name, getattr(policy, name))
    sys.modules[__name__] = implementation
