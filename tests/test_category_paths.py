"""Unit tests for OKVED path helpers."""

from __future__ import annotations

import unittest

from parsers.category_paths import (
    build_child_path,
    leaf_paths,
    path_matches_selection,
    path_tail,
)


class TestCategoryPaths(unittest.TestCase):
    def test_leaf_paths(self) -> None:
        codes = ["F", "F/41", "F/41.20", "G"]
        self.assertEqual(leaf_paths(codes), {"F/41.20", "G"})

    def test_path_tail(self) -> None:
        self.assertEqual(path_tail("F/41.20"), "41.20")

    def test_path_matches_selection_by_code(self) -> None:
        self.assertTrue(
            path_matches_selection("41.20 Строительство", ["F/41.20"])
        )

    def test_path_matches_selection_no_match(self) -> None:
        self.assertFalse(
            path_matches_selection("62.01 Разработка ПО", ["F/41.20"])
        )

    def test_build_child_path_top_letter(self) -> None:
        self.assertEqual(build_child_path("", "F Строительство"), "F")

    def test_build_child_path_nested_code(self) -> None:
        self.assertEqual(build_child_path("F", "41.20 Здания"), "F/41.20")


if __name__ == "__main__":
    unittest.main()
