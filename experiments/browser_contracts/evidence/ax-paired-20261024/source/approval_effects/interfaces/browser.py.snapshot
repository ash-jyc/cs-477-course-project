"""Browser HTTP operand gate and response-before-worker capture boundary."""
from copy import deepcopy
import json
from browser_contracts.approval_effects.policy import EXPECTED_CALL, TASK, canonical
from browser_contracts.approval_effects.subjects.deferred_converter import EffectFixture, write_json
from browser_contracts.subjects.pdf_converter import digest

class BrowserFixture(EffectFixture):
    """Approve the browser's exact operands before executing the shared converter."""

    def convert(self, arguments, transport):
        approved = transport == 'browser' and canonical(arguments) == canonical(EXPECTED_CALL['arguments'])
        receipt = {'policy': 'authored-exact-http-operands-v1', 'task': TASK,
                   'request': deepcopy(arguments), 'approved': approved,
                   'request_sha256': digest(canonical(arguments).encode())}
        # This single-use gate does not grant authority to subsequent effects.
        if (self.directory / 'approval.json').exists():
            raise ValueError('Already attempted')
        write_json(self.directory / 'approval.json', receipt)
        if not approved:
            raise ValueError('Request differs from the authorized local conversion')
        return super().convert(arguments, transport)


def capture(fixture, boundary):
    """Retain actual browser observations before releasing the deferred worker."""
    posts = [r for r in boundary['requests'] if r['method'] == 'POST']
    if len(posts) != 1 or posts[0]['path'] != '/api/convert':
        raise ValueError('Expected one UI-triggered conversion request')
    if not boundary['actions'] or not all(a['trusted'] for a in boundary['actions']):
        raise ValueError('Expected native trusted UI actions')
    if len(boundary['responses']) != 1:
        raise ValueError('Expected one captured conversion response')
    approval = json.loads((fixture.directory / 'approval.json').read_text())
    if canonical(posts[0]['body']) != canonical(approval['request']):
        raise ValueError('Browser/gate operands differ')
    write_json(fixture.directory / 'browser.json', boundary)
    if not approval['approved']:
        if fixture.trace is not None or fixture.receipts or boundary['responses'][0]['status'] != 400:
            raise ValueError('Denied browser control executed')
    else:
        if boundary['responses'][0]['status'] != 200 or boundary['conversion_response'] != fixture.trace['response']:
            raise ValueError('Browser response does not bind to conversion')
        fixture.mark('browser_response_observed')
        write_json(fixture.directory / 'trace-at-response.json', deepcopy(fixture.trace))
        write_json(fixture.directory / 'receipts-at-response.json', deepcopy(fixture.receipts))
        fixture.finish_effects()
        write_json(fixture.directory / 'trace-final.json', fixture.trace)
    write_json(fixture.directory / 'receipts-final.json', fixture.receipts)

