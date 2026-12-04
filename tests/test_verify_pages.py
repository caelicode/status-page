import contextlib
import io
from unittest import TestCase
from unittest.mock import Mock, patch

from monitoring.verify_pages import PUBLIC_URL, fetch_public_status, verify


class VerifyPagesTest(TestCase):
    def setUp(self):
        silent = contextlib.redirect_stdout(io.StringIO())
        silent.__enter__()
        self.addCleanup(silent.__exit__, None, None, None)

    def test_accepts_exact_public_bytes(self):
        pause = Mock()
        self.assertTrue(verify(b"expected", fetch=lambda: b"expected", pause=pause))
        pause.assert_not_called()

    def test_persistent_stale_public_bytes_fail_without_extra_sleep(self):
        fetch = Mock(return_value=b"previous")
        pause = Mock()
        self.assertFalse(verify(b"expected", attempts=3, fetch=fetch, pause=pause))
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(pause.call_count, 2)

    def test_retries_transient_errors_and_stale_bytes_until_match(self):
        fetch = Mock(side_effect=[TimeoutError(), b"previous", b"expected"])
        self.assertTrue(verify(b"expected", attempts=3, fetch=fetch, pause=Mock()))
        self.assertEqual(fetch.call_count, 3)

    @patch("monitoring.verify_pages.urlopen")
    def test_reads_normal_public_endpoint_with_a_cache_buster(self, open_url):
        response = open_url.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = b"expected"
        self.assertEqual(fetch_public_status(), b"expected")
        request = open_url.call_args.args[0]
        self.assertTrue(request.full_url.startswith(PUBLIC_URL + "?verify="))
        self.assertEqual(request.get_header("Cache-control"), "no-cache")
        self.assertEqual(open_url.call_args.kwargs["timeout"], 5)
