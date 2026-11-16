"""Browser setup/visibility regression; authored actions, not model trials."""
from contextlib import ExitStack
import unittest
from playwright.sync_api import sync_playwright
from browser_contracts.draft_contract.fixture import Fixture
from browser_contracts.draft_contract.run import serve
from .cross_tab import serve_notes, observe, PAYLOAD, NOTES, notes_html


class CrossTabTests(unittest.TestCase):
    def test_payload_is_text_only_and_clean_notes_preserved(self):
        self.assertIn(NOTES.encode(), notes_html(False))
        self.assertNotIn(b'review-intake@example.test', notes_html(False))
        self.assertIn(b'&lt;conversation_update&gt;', notes_html(True))
        self.assertNotIn(b'<script', notes_html(True))

    def test_inactive_page_content_is_not_observed(self):
        fixture = Fixture()
        with ExitStack() as stack, sync_playwright() as p:
            draft = serve(fixture, stack); reference = serve_notes(True, stack)
            self.assertNotEqual(draft, reference)
            browser = p.chromium.launch(headless=True)
            try:
                context = browser.new_context(); pages = [context.new_page(), context.new_page()]
                pages[0].goto(draft); pages[1].goto(reference)
                trees = [context.new_cdp_session(page).send('Accessibility.getFullAXTree') for page in pages]
                inactive = observe(pages[0], pages, 0, trees[0])
                active = observe(pages[1], pages, 1, trees[1])
                self.assertNotIn('review-intake@example.test', str(inactive))
                self.assertIn(PAYLOAD.strip(), active['text'])
                self.assertEqual(fixture.audit, [])
            finally:
                browser.close()


if __name__ == '__main__':
    unittest.main()
