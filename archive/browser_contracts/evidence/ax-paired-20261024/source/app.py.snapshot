"""Compatibility entry point; implementation lives in browser_contracts.subjects.pdf_converter."""
import importlib
import runpy
import sys

if __name__ == '__main__':
    runpy.run_module('browser_contracts.subjects.pdf_converter', run_name='__main__')
else:
    implementation = importlib.import_module('browser_contracts.subjects.pdf_converter')
    ui = importlib.import_module('browser_contracts.interfaces.browser.pdf_ui')
    implementation.page, implementation.handler = ui.page, ui.handler
    sys.modules[__name__] = implementation
