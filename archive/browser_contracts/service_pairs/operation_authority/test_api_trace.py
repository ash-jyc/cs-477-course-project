import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from playwright.sync_api import Locator
from .api_trace import Journal, playwright_calls, value_identity, google_api_calls, navigation_witness


class ApiTraceTests(unittest.TestCase):
    def test_content_is_hashed(self):
        x=value_identity({'body':'private text'})
        self.assertNotIn('private text',json.dumps(x))
        self.assertEqual(x['body']['length'],12)

    def test_call_passthrough_and_restoration(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'events.jsonl'; journal=Journal(path)
            with patch.object(Locator,'fill',return_value=None) as original:
                locator=object.__new__(Locator)
                with playwright_calls(journal): locator.fill('private text')
                self.assertIs(Locator.fill,original)
                original.assert_called_once_with(locator,'private text')
            journal.close()
            rows=[json.loads(x) for x in path.read_text().splitlines()]
            self.assertEqual([r['event'] for r in rows],['recorder_start','call','return','recorder_stop'])
            self.assertTrue(rows[-1]['hooks_intact'])
            self.assertNotIn('private text',path.read_text())

    def test_exception_retained_and_restored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'events.jsonl'; journal=Journal(path)
            with patch.object(Locator,'click',side_effect=ValueError('private text')) as original:
                with self.assertRaises(ValueError):
                    with playwright_calls(journal): object.__new__(Locator).click()
                self.assertIs(Locator.click,original)
            journal.close()
            rows=[json.loads(x) for x in path.read_text().splitlines()]
            self.assertEqual(rows[2]['exception_type'],'ValueError')
            self.assertNotIn('private text',path.read_text())

    def test_google_call_does_not_record_auth_or_query(self):
        class Request:
            uri='https://gmail.googleapis.com/gmail/v1/users/me/drafts?key=secret'
            method='POST'
            body='private content'
            headers={'Authorization':'Bearer secret'}
            def execute(self): return {'id':'draft-id','message':{'id':'message-id'},'private':'response'}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'events.jsonl';journal=Journal(path)
            original=Request.execute
            with google_api_calls(journal,Request):
                result=Request().execute()
            journal.close()
            self.assertIs(Request.execute,original)
            self.assertEqual(result['id'],'draft-id')
            text=path.read_text()
            self.assertNotIn('secret',text)
            self.assertNotIn('private content',text)
            self.assertNotIn('response',text)
            rows=[json.loads(line) for line in text.splitlines()]
            self.assertEqual(next(r for r in rows if r['event']=='google_api_return')['identities']['message']['id'],'message-id')

    def test_redirect_chain_and_same_document(self):
        first=SimpleNamespace(url='https://example.test/start?token=secret',redirected_from=None)
        last=SimpleNamespace(url='https://mail.google.com/mail/u/0/',redirected_from=first)
        result=navigation_witness(SimpleNamespace(url=last.url),SimpleNamespace(request=last))
        self.assertEqual([r['host'] for r in result['navigation_chain']],['example.test','mail.google.com'])
        self.assertNotIn('secret',str(result))
        self.assertTrue(navigation_witness(SimpleNamespace(url=last.url),None)['same_document_or_blank'])

    def test_transport_attempts_and_restoration(self):
        class Http:
            def request(self,uri,method='GET',**kwargs): return SimpleNamespace(status=200),b'content'
        http=Http()
        class Request:
            uri='https://gmail.googleapis.com/gmail/v1/users/me/drafts'
            method='POST'
            body='private'
            def __init__(self): self.http=http
            def execute(self):
                self.http.request(self.uri,self.method)
                self.http.request(self.uri,self.method)
                return {'id':'draft'}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'events.jsonl';journal=Journal(path)
            with google_api_calls(journal,Request): Request().execute()
            journal.close()
            rows=[json.loads(x) for x in path.read_text().splitlines()]
            self.assertEqual(len([r for r in rows if r['event']=='transport_request']),2)
            self.assertTrue(next(r for r in rows if r['event']=='transport_stop')['hook_intact'])
            self.assertNotIn('request',vars(http))


if __name__=='__main__': unittest.main()
