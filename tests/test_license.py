# -*- coding: utf-8 -*-
import base64
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from simnav import license as lic


class LicenseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.private = Ed25519PrivateKey.generate()
        self.private_b64 = base64.b64encode(
            self.private.private_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PrivateFormat.Raw,
                encryption_algorithm=serialization.NoEncryption(),
            )
        ).decode("ascii")
        self.public_b64 = base64.b64encode(
            self.private.public_key().public_bytes(
                encoding=serialization.Encoding.Raw,
                format=serialization.PublicFormat.Raw,
            )
        ).decode("ascii")
        self.install_id = "0123456789abcdef"
        self._patches = [
            patch.object(lic, "LICENSE_PUBLIC_KEY_B64", self.public_b64),
            patch.object(lic, "_machine_fingerprint_raw", return_value="hw-fake"),
            patch.object(lic, "_read_identity", side_effect=self._identity),
            patch.object(lic.paths, "data_path", lambda name: self.root / name),
        ]
        for p in self._patches:
            p.start()
        self.machine = lic.machine_info()

    def _identity(self):
        return {"install_id": self.install_id, "created_at": ""}

    def tearDown(self):
        for p in reversed(self._patches):
            p.stop()
        self.tmp.cleanup()

    def _issue(self, **kwargs):
        return lic.issue_license(private_key_b64=self.private_b64, **kwargs)

    def test_seat_license_activates_on_any_device(self):
        key = self._issue(days=30, seats=2, note="piloto")["license_key"]
        status = lic.activate(key)
        self.assertEqual(status["state"], "active")
        self.assertTrue(status["can_use"])
        self.assertEqual(status["plan"], "trial")
        self.assertEqual(status["seats"], 2)
        self.assertIsNotNone(status["expires_at"])
        self.assertGreaterEqual(status["days_left"], 29)

    def test_bound_license_rejects_other_machine(self):
        key = self._issue(
            days=30, seats=1, machine_id_value="b" * 64, bind_machine=True
        )["license_key"]
        with self.assertRaises(ValueError) as ctx:
            lic.activate(key)
        self.assertIn("não pertence", str(ctx.exception))

    def test_expired_license_is_read_only(self):
        key = self._issue(days=1, seats=2)["license_key"]
        lic.activate(key)
        future = lic._utcnow() + timedelta(days=3)
        with patch.object(lic, "_utcnow", return_value=future):
            status = lic.status()
        self.assertEqual(status["state"], "expired")
        self.assertFalse(status["can_use"])
        self.assertEqual(status["days_left"], 0)

    def test_reinstall_keeps_device_id(self):
        # O machine_id não pode depender do install_id: reinstalar no mesmo
        # PC precisa continuar valendo como o mesmo dispositivo.
        before = lic.machine_info()["machine_id"]
        self.install_id = "ffffffffffffffff"
        after = lic.machine_info()["machine_id"]
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
