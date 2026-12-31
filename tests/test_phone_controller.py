"""The controller is off by default, starts on demand, and leaves nothing behind.

The operator's rules, encoded: nothing listens when TTV launches, the toggle is what
opens the door, and stopping closes it completely.
"""
import socket
import tempfile
import unittest
from pathlib import Path

from ttv.phone.phone_panel import PhoneAccessController
from ttv.phone.phone_server import hash_passphrase


def listening(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.4)
        return probe.connect_ex(("127.0.0.1", port)) == 0


class ControllerTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="ttv-phone-ctl-"))
        self.port = 8797
        self.control = PhoneAccessController(self.base)
        self.control.update(ssh_bind="127.0.0.1", port=self.port, ssh_port=2298)

    def tearDown(self):
        self.control.stop()
        import shutil
        shutil.rmtree(self.base, ignore_errors=True)

    def test_it_is_off_and_listening_to_nothing(self):
        self.assertFalse(self.control.is_on)
        self.assertIn("Off", self.control.status())
        self.assertFalse(listening(self.port))

    def test_it_refuses_to_start_without_a_passphrase(self):
        ok, detail = self.control.start()
        self.assertFalse(ok)
        self.assertIn("passphrase", detail.lower())
        self.assertFalse(listening(self.port))

    def test_it_refuses_to_start_without_an_address(self):
        self.control.update(ssh_bind="")
        self.control.set_passphrase("Correct9x")
        ok, detail = self.control.start()
        self.assertFalse(ok)
        self.assertIn("meshnet", detail.lower())

    def test_the_toggle_opens_and_closes_it(self):
        self.control.set_passphrase("Correct9x")
        ok, url = self.control.start()
        self.assertTrue(ok, url)
        self.assertTrue(listening(self.port))
        self.assertIn("On", self.control.status())

        self.control.stop()
        self.assertFalse(self.control.is_on)
        self.assertFalse(listening(self.port))
        self.assertIn("Off", self.control.status())

    def test_the_passphrase_is_stored_as_a_scrypt_record(self):
        self.control.set_passphrase("Correct9x")
        record = self.control.settings["passphrase"]
        self.assertTrue(record.startswith("scrypt$"))
        self.assertNotIn("Correct9x", record)

    def test_closing_stops_it(self):
        self.control.set_passphrase("Correct9x")
        self.control.start()
        self.assertTrue(listening(self.port))
        # This is what the main window does in closeEvent.
        self.control.stop()
        self.assertFalse(listening(self.port))


if __name__ == "__main__":
    unittest.main()
