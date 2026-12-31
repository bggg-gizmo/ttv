"""The short-lived SSH door: forward yes, everything else no, and it closes itself.

These run a real SSH server and a real client against it, because the behaviours that
matter - a refused shell, a refused destination, a refused key, a listener that
disappears - cannot be tested by reading code.
"""
import asyncio
import shutil
import tempfile
import unittest
from pathlib import Path

import asyncssh

from ttv.phone.phone_ssh import SshDoor

WEB_PORT = 8790
SSH_PORT = 8791
TTL = 2


async def web_server():
    """Stands in for TTV's web server on the loopback interface."""
    async def handle(reader, writer):
        await reader.read(100)
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nwebok")
        await writer.drain()
        writer.close()
    return await asyncio.start_server(handle, "127.0.0.1", WEB_PORT)


class SshDoorTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="ttv-ssh-test-"))
        self.good = asyncssh.generate_private_key("ssh-ed25519")
        self.bad = asyncssh.generate_private_key("ssh-ed25519")
        self.key_file = self.base / "client_key"
        self.key_file.write_bytes(self.good.export_private_key())
        self.bad_file = self.base / "bad_key"
        self.bad_file.write_bytes(self.bad.export_private_key())

        self.door = SshDoor(self.base, bind="127.0.0.1", port=SSH_PORT,
                            forward_target=("127.0.0.1", WEB_PORT), ttl=TTL)
        self.door.add_authorized_key(self.good.export_public_key().decode())
        self.web = await web_server()
        self.opened = self.door.open(client_ip="127.0.0.1")
        await asyncio.sleep(0.4)

    async def asyncTearDown(self):
        self.door.close()
        self.web.close()
        shutil.rmtree(self.base, ignore_errors=True)

    async def connect(self, key):
        return await asyncssh.connect("127.0.0.1", port=SSH_PORT, username="ttv",
                                      client_keys=[key], known_hosts=None)

    def log_text(self):
        return (self.base / "logs" / "phone-ssh.log").read_text(encoding="utf-8")

    async def test_it_opens_on_the_address_it_was_given(self):
        self.assertTrue(self.opened["opened"], self.opened.get("detail"))
        self.assertEqual(self.opened["bind"], "127.0.0.1")
        self.assertEqual(self.opened["port"], SSH_PORT)
        self.assertGreater(self.opened["expires_in"], 0)

    async def test_the_permitted_forward_works(self):
        connection = await self.connect(self.key_file)
        try:
            reader, writer = await connection.open_connection("127.0.0.1", WEB_PORT)
            writer.write(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
            await writer.drain()
            reply = await asyncio.wait_for(reader.read(60), timeout=10)
            self.assertIn(b"200 OK", reply)
            writer.close()
        finally:
            connection.close()

    async def test_a_shell_is_refused(self):
        connection = await self.connect(self.key_file)
        try:
            with self.assertRaises(Exception):
                await connection.create_process()
        finally:
            connection.close()

    async def test_a_forward_to_another_destination_is_refused(self):
        connection = await self.connect(self.key_file)
        try:
            with self.assertRaises(asyncssh.ChannelOpenError):
                await connection.open_connection("127.0.0.1", 8099)
        finally:
            connection.close()

    async def test_a_key_that_was_never_authorised_is_refused(self):
        with self.assertRaises(Exception):
            await self.connect(self.bad_file)

    async def test_the_log_records_the_refused_key_fingerprint(self):
        with self.assertRaises(Exception):
            await self.connect(self.bad_file)
        text = self.log_text()
        self.assertIn(self.bad.get_fingerprint(), text)
        self.assertIn('"accepted": false', text)

    async def test_the_window_closes_on_its_own(self):
        await asyncio.sleep(TTL + 1.2)
        with self.assertRaises(Exception):
            await asyncio.wait_for(asyncio.open_connection("127.0.0.1", SSH_PORT), timeout=3)
        self.assertIn('"event": "closed"', self.log_text())


if __name__ == "__main__":
    unittest.main()
