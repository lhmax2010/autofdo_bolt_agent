"""Compare OF-C fixture outputs with the pinned Chromium module."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
import os
import unittest

from orders import chromium_order, drop_hot, profile_threshold, sample_entry


class Orders(unittest.TestCase):
    def test_chromium_fixture(self):
        runs = [["main", "open", "decode", "finish"], ["main", "open", "decode", "finish"]]
        expected = ["main", "open", "decode", "finish"]
        if reference := os.environ.get("CHROMIUM_CLUSTER_REFERENCE"):
            spec = spec_from_file_location("upstream", Path(reference))
            upstream = module_from_spec(spec)
            spec.loader.exec_module(upstream)
            self.assertEqual(upstream.Clustering.ClusteredSymbolLists(runs, None), expected)
        self.assertEqual(chromium_order([runs[0] + ["open"], runs[1]]), expected)

    def test_chromium_disconnected_fixture(self):
        runs = [["b", "c", "d"], ["x", "y"]]
        expected = ["b", "c", "d", "x", "y"]
        if reference := os.environ.get("CHROMIUM_CLUSTER_REFERENCE"):
            spec = spec_from_file_location("upstream", Path(reference))
            upstream = module_from_spec(spec)
            spec.loader.exec_module(upstream)
            self.assertEqual(upstream.Clustering.ClusteredSymbolLists(runs, None), expected)
        self.assertEqual(chromium_order(runs), expected)

    def test_threshold_and_unique_elf_bytes(self):
        symbols = [SimpleNamespace(name=name, address=20, size=10) for name in ("one", "alias")]
        order, count = drop_hot(["untouched", "one", "alias", "edge"], symbols,
                                {"one": 3, "alias": 7, "edge": 2}, 2)
        self.assertEqual(order, ["untouched", "edge"])
        self.assertEqual((count["removed_names"], count["removed_elf_bytes"]), (2, 10))
        self.assertEqual(sample_entry({"total": 9, "body": [{"line": 1, "samples": 3}]}), 3)
        self.assertEqual(profile_threshold("with count >= 2 account for 99% of the total counts.\n"
                                           "with count >= 1 account for 99.9999% of the total counts."), 2)


if __name__ == "__main__":
    unittest.main()
