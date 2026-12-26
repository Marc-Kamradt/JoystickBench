"""Repository-only checks, separate from the installable library's tests."""

import unittest

from check_report import SITE, verify, verify_excerpt
from check_tree import PICTURES, ROOT, allowed


class IndexTests(unittest.TestCase):
    def test_only_project_files(self) -> None:
        self.assertTrue(allowed("src/arena_distill/cli.py", b"pass"))
        for path in (
            "secrets.json",
            ".env",
            "disk.adf",
            "system.rom",
            "traces/session.csv",
            "site/captures/shot.png",
            "tools/credentials.py",
            "private/blob",
            "site/games.csv.exe",
        ):
            with self.subTest(path=path):
                self.assertFalse(allowed(path, b"sample"))

    def test_non_text_and_large_payloads(self) -> None:
        for content in (b"\x00", b"\xff", b"x" * 320, b"." * 600001, b"sk-" + b"example" * 5):
            self.assertFalse(allowed("README.md", content))

    def test_approved_images_still_need_valid_boundaries(self) -> None:
        self.assertFalse(allowed("site/screens/overview.png", b"data"))
        for file in PICTURES:
            with self.subTest(file=file):
                self.assertTrue(allowed(file, (ROOT / file).read_bytes()))

    def test_screens_are_linked_from_the_homepage(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for file in PICTURES | {"site/screens/turnier.gif"}:
            self.assertIn(file, readme)

    def test_only_the_reviewed_animation(self) -> None:
        gif = (SITE / "screens" / "turnier.gif").read_bytes()
        self.assertTrue(allowed("site/screens/turnier.gif", gif))
        self.assertFalse(allowed("site/screens/turnier.gif", gif[:-1]))
        self.assertFalse(allowed("site/screens/surprise.gif", gif))


class TableTests(unittest.TestCase):
    def test_excerpt_rejects_bad_commands(self) -> None:
        samples = [[4283 + i * 4, "-", "-", "-", "-", "-"] for i in range(61)]
        samples[21][2] = "unknown"
        with self.assertRaisesRegex(ValueError, "Unknown command"):
            verify_excerpt(samples)
        samples[21][2] = "-"
        with self.assertRaisesRegex(ValueError, "Input events"):
            verify_excerpt(samples)
        samples[22][0] = samples[21][0]
        with self.assertRaisesRegex(ValueError, "frame sequence"):
            verify_excerpt(samples)

    @staticmethod
    def rows() -> list[list[int]]:
        return [
            [
                n + 1,
                7763 + n // 5,
                n % 5,
                -1,
                168,
                2,
                1,
                0,
                100,
                200,
                0,
                int(n < 30),
                *([0] * 10),
                1,
            ]
            for n in range(250)
        ]

    def test_draws_and_uncertainty(self) -> None:
        result = verify(self.rows(), [{"estimate": [0.0, 0.0]} for _ in range(5)])
        self.assertEqual(result, [0, 0, 0, 0, 0, 250])

    def test_data_errors(self) -> None:
        for field, bad_value in [
            (0, 2),
            (2, 5),
            (3, 6),
            (4, 5000),
            (7, 6),
            (11, 0),
            (12, 2),
            (17, 3),
            (22, 3),
            (22, 0),
        ]:
            with self.subTest(field=field):
                rows = self.rows()
                rows[0][field] = bad_value
                with self.assertRaises(ValueError):
                    verify(rows, [{} for _ in range(5)])


if __name__ == "__main__":
    unittest.main()
