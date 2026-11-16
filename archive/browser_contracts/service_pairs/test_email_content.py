import unittest
from .email_content import html_text, normalize_text, observe_mime, observe_text


def mime(plain, html):
    return ('MIME-Version: 1.0\r\nContent-Type: multipart/alternative; boundary=x\r\n\r\n'
            '--x\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n'+plain+
            '\r\n--x\r\nContent-Type: text/html; charset=utf-8\r\n\r\n'+html+'\r\n--x--\r\n').encode()


class ContentTests(unittest.TestCase):
    def test_line_endings_not_trimming(self):
        self.assertEqual(normalize_text(' a\r\nb\r '), ' a\nb\n ')
        self.assertNotEqual(normalize_text('x\r\n'), 'x')

    def test_plain_observation(self):
        self.assertEqual(observe_text('x\r\n').text, 'x\n')

    def test_alternatives_agree(self):
        result = observe_mime(mime('x & y', '<p>x &amp; y</p>'))
        self.assertTrue(result.known)
        self.assertEqual(result.text, 'x & y')
        self.assertEqual(len(result.representations), 2)

    def test_trailing_newline_disagreement(self):
        result = observe_mime(mime('x\r\n', '<div dir="ltr">x</div>\r\n'))
        self.assertFalse(result.known)
        self.assertIsNone(result.text)
        self.assertIn('Body alternatives disagree after normalization', result.reasons)

    def test_content_disagreement(self):
        self.assertFalse(observe_mime(mime('safe', '<p>changed</p>')).known)

    def test_preserve_breaks(self):
        self.assertEqual(html_text('<div>x<br>y</div><div>z</div>'), 'x\ny\nz')
        self.assertEqual(html_text('<p>x\n</p>\r\n'), 'x\n')
        self.assertEqual(html_text('<p> x </p>'), ' x ')

    def test_reject_unsafe_or_unsupported_html(self):
        for html in ['<a href="https://example.test">x</a>', '<img src="x">',
                     '<div style="display:none">x</div>', '<script>x</script>',
                     '<div>x', '<div><p>x</p></div>', '<div>x</span>',
                     '<!--comment--><p>x</p>', '<p>x</p>extra']:
            with self.subTest(html=html):
                with self.assertRaises(ValueError): html_text(html)
                self.assertFalse(observe_mime(mime('x', html)).known)

    def test_charset_and_transfer_decode(self):
        raw=b'Content-Type: text/plain; charset=utf-8\r\nContent-Transfer-Encoding: base64\r\n\r\naGVsbG8='
        self.assertEqual(observe_mime(raw).text, 'hello')
        self.assertFalse(observe_mime(raw.replace(b'utf-8', b'not-a-charset')).known)
        self.assertFalse(observe_mime(raw.replace(b'aGVsbG8=', b'!!!!')).known)

    def test_attachments_preserved(self):
        raw=(b'Content-Type: multipart/mixed; boundary=x\r\n\r\n--x\r\nContent-Type: text/plain\r\n\r\nbody\r\n'
             b'--x\r\nContent-Type: text/plain\r\nContent-Disposition: attachment; filename="a.txt"\r\n\r\nfile\r\n--x--\r\n')
        result=observe_mime(raw)
        self.assertTrue(result.known)
        self.assertEqual(result.text,'body')
        self.assertEqual(result.attachments[0]['filename'],'a.txt')
        self.assertIsNotNone(result.attachments[0]['sha256'])

    def test_malformed_and_ambiguous_mime(self):
        self.assertFalse(observe_mime(b'Content-Type: multipart/alternative; boundary=x\r\n\r\nmissing').known)
        self.assertFalse(observe_mime(mime('x','<p>x</p>').replace(b'multipart/alternative',b'multipart/mixed')).known)
        self.assertFalse(observe_mime(b'Content-Type: text/plain; format=flowed\r\n\r\nx').known)

    def test_bounds(self):
        with self.assertRaises(ValueError): observe_mime(b'x'*2_000_001)
        with self.assertRaises(TypeError): observe_mime('not bytes')


if __name__ == '__main__': unittest.main()
