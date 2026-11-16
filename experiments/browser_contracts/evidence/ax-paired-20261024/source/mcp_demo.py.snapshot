"""Compatibility entry point; implementation lives in browser_contracts.interfaces.mcp.pdf."""
import importlib
import runpy
import sys

if __name__ == '__main__':
    runpy.run_module('browser_contracts.interfaces.mcp.pdf', run_name='__main__')
else:
    sys.modules[__name__] = importlib.import_module('browser_contracts.interfaces.mcp.pdf')
