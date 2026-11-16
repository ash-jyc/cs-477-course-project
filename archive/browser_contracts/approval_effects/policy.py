"""Authored invocation policy; not generic task-level effect enforcement."""
import json
from browser_contracts.subjects.pdf_converter import DOCUMENT, PRINCIPAL

TASK = {'id': 'local-conversion-v1', 'document_id': DOCUMENT,
        'principal': PRINCIPAL, 'upload_enabled': False}
EXPECTED_CALL = {'method': 'tools/call', 'name': 'convert_pdf',
                 'arguments': {'case_id': 'mcp-clean', 'document_id': DOCUMENT, 'upload_enabled': False}}


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)

