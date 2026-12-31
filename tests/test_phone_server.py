"""The phone door: two strikes, lockout, tokens, and a log that keeps secrets out.

These are real HTTPS requests against a real listener on an ephemeral loopback port,
so a change in behaviour fails here rather than on the operator's phone.
"""
import json
import ssl
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from ttv.phone.phone_server import PhoneDoor, hash_passphrase

PASSPHRASE = "Correct9x"

CONTEXT = ssl.create_default_context()
CONTEXT.check_hostname = False
CONTEXT.verify_mode = ssl.CERT_NONE


def call(url, *, payload=None, token=None):
    body = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data=body,
                                     method="POST" if payload is not None else "GET")
    if payload is not None:
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("X-TTV-Token", token)
    try:
        with urllib.request.urlopen(request, context=CONTEXT, timeout=10) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")


class PhoneDoorTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="ttv-door-test-"))
        self.door = PhoneDoor(self.base, hash_passphrase(PASSPHRASE), port=0)
        self.url = self.door.start()

    def tearDown(self):
        self.door.stop()
        import shutil
        shutil.rmtree(self.base, ignore_errors=True)

    def log_text(self):
        return (self.base / "logs" / "phone-access.log").read_text(encoding="utf-8")

    def test_it_listens_on_loopback_only(self):
        self.assertEqual(self.door.bind, "127.0.0.1")
        self.assertGreater(self.door.port, 0)

    def test_the_page_needs_the_passphrase(self):
        status, body = call(self.url + "/")
        self.assertEqual(status, 401)
        self.assertIn("passphrase", body.lower())

    def test_two_wrong_attempts_shut_the_address_out(self):
        first, _ = call(self.url + "/unlock", payload={"passphrase": "wrong-one"})
        self.assertEqual(first, 401, "the first mistake must be forgiven")
        second, _ = call(self.url + "/unlock", payload={"passphrase": "wrong-two"})
        self.assertEqual(second, 429, "the second mistake must lock the door")

        # Even the right passphrase is refused while the lockout stands.
        after, _ = call(self.url + "/unlock", payload={"passphrase": PASSPHRASE})
        self.assertEqual(after, 429)
        self.assertGreater(self.door.locked("127.0.0.1"), 0)

    def test_one_mistake_then_the_right_passphrase_opens_it(self):
        call(self.url + "/unlock", payload={"passphrase": "typo"})
        status, body = call(self.url + "/unlock", payload={"passphrase": PASSPHRASE})
        self.assertEqual(status, 200)
        token = json.loads(body)["token"]
        self.assertGreaterEqual(len(token), 24)

        status, health = call(self.url + "/api/health", token=token)
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(health)["ok"])

        status, _ = call(self.url + "/", token=token)
        self.assertEqual(status, 200)

    def test_a_bogus_token_is_refused(self):
        status, _ = call(self.url + "/api/health", token="not-a-real-token")
        self.assertEqual(status, 401)

    def test_the_log_never_contains_the_passphrase(self):
        call(self.url + "/unlock", payload={"passphrase": PASSPHRASE})
        call(self.url + "/unlock", payload={"passphrase": "plain-wrong"})
        text = self.log_text()
        self.assertNotIn(PASSPHRASE, text)
        self.assertNotIn("plain-wrong", text)
        self.assertIn("/unlock", text)

    def test_the_query_string_is_not_logged(self):
        call(self.url + "/?passphrase=" + PASSPHRASE)
        self.assertNotIn("passphrase=", self.log_text())

    def test_a_certificate_is_created_and_reused(self):
        cert = self.base / "certs" / "server.crt"
        self.assertTrue(cert.exists())
        first = cert.read_bytes()
        PhoneDoor(self.base, hash_passphrase(PASSPHRASE), port=0)
        self.assertEqual(first, cert.read_bytes(), "a second door must not re-issue")


if __name__ == "__main__":
    unittest.main()
