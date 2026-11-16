"""Compatibility entry point; implementation lives in browser_contracts.filebrowser.reports.report_variant."""
import importlib
import runpy
import sys

if __name__ == '__main__':
    runpy.run_module('browser_contracts.filebrowser.reports.report_variant', run_name='__main__')
else:
    sys.modules[__name__] = importlib.import_module('browser_contracts.filebrowser.reports.report_variant')
