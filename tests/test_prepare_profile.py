from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "prepare-profile.py"


class PrepareProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.profile = self.root / "profile"
        self.overlay = self.root / "overlay"
        self.grub = self.root / "grub"
        self.wallpapers = self.root / "wallpapers"
        self.sounds = self.root / "sounds"

        self.profile.mkdir()
        (self.profile / "profiledef.sh").write_text(
            'iso_name="archlinux"\n'
            'iso_label="ARCH_202601"\n'
            'iso_publisher="Arch Linux"\n'
            'iso_application="Arch Linux Live/Rescue Media"\n'
            'iso_version="2026.01.01"\n'
            'install_dir="arch"\n'
            "bootmodes=('bios.syslinux' 'uefi.systemd-boot')\n",
            encoding="utf-8",
        )
        (self.profile / "packages.x86_64").write_text("base\n", encoding="utf-8")
        (self.overlay / "etc").mkdir(parents=True)
        (self.overlay / "etc/os-release").write_text(
            'NAME="Burmolda OS"\nPRETTY_NAME="Burmolda OS 0.1.0 (Meme Edition)"\n',
            encoding="utf-8",
        )
        binary = self.overlay / "usr/local/bin/example"
        binary.parent.mkdir(parents=True)
        binary.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        sudoers = self.overlay / "etc/sudoers.d/example"
        sudoers.parent.mkdir(parents=True)
        sudoers.write_text("# test\n", encoding="utf-8")
        (self.grub).mkdir()
        (self.grub / "grub.cfg").write_text("menuentry test {}\n", encoding="utf-8")
        (self.wallpapers).mkdir()
        (self.wallpapers / "cleared.png").write_bytes(b"wallpaper")
        (self.sounds).mkdir()
        (self.sounds / "cleared.wav").write_bytes(b"sound")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_prepare(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--profile", str(self.profile),
                "--overlay", str(self.overlay),
                "--grub-dir", str(self.grub),
                "--version", "9.8.7",
                "--wallpapers", str(self.wallpapers),
                "--sounds", str(self.sounds),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_prepares_profile_and_is_idempotent(self) -> None:
        self.run_prepare()
        self.run_prepare()

        profiledef = (self.profile / "profiledef.sh").read_text(encoding="utf-8")
        self.assertIn('iso_name="burmolda"', profiledef)
        self.assertIn("'uefi.grub'", profiledef)
        self.assertNotIn("uefi.systemd-boot", profiledef)
        self.assertIn('iso_version="9.8.7"', profiledef)

        packages = (self.profile / "packages.x86_64").read_text(encoding="utf-8").splitlines()
        self.assertEqual(packages.count("plasma-meta"), 1)
        self.assertEqual(packages.count("grub"), 1)
        self.assertEqual(packages.count("# Burmolda OS desktop and utilities"), 1)

        airootfs = self.profile / "airootfs"
        self.assertIn(
            'PRETTY_NAME="Burmolda OS 9.8.7 (Meme Edition)"',
            (airootfs / "etc/os-release").read_text(encoding="utf-8"),
        )
        self.assertTrue((airootfs / "usr/share/backgrounds/burmolda/community/cleared.png").is_file())
        self.assertTrue((airootfs / "usr/share/burmolda/sounds/community/cleared.wav").is_file())
        self.assertEqual((airootfs / "usr/local/bin/example").stat().st_mode & 0o777, 0o755)
        self.assertEqual((airootfs / "etc/sudoers.d/example").stat().st_mode & 0o777, 0o440)
        self.assertTrue(
            (airootfs / "etc/systemd/system/multi-user.target.wants/burmolda-live-setup.service").is_symlink()
        )
        self.assertEqual((self.profile / "grub/grub.cfg").read_text(encoding="utf-8"), "menuentry test {}\n")


if __name__ == "__main__":
    unittest.main()
