"""Reject null bytes and unencodable file names before file IO can
change a graph, iterator, or file.
"""

import os
import pytest

import planarity


class TestPlanarityFullStringInput:
    G6 = f">>graph6<<A_{os.linesep}"

    def test_gp_ReadFromString_rejects_input_with_null_byte(self):
        graph = planarity.Graph()
        with pytest.raises(ValueError, match="null byte"):
            graph.gp_ReadFromString(str(self.G6) + "\0")

    def test_gp_ReadFromString_accepts_valid_input_after_input_with_null_byte(self):
        graph = planarity.Graph()

        with pytest.raises(ValueError, match="null byte"):
            graph.gp_ReadFromString(str(self.G6) + "\0")

        assert graph.gp_GetN() == 0

        graph.gp_ReadFromString(str(self.G6))
        assert graph.gp_GetN() == 2
        assert graph.gp_GetM() == 1

    def test_g6_InitReaderWithString_rejects_input_with_null_byte(self):
        graph = planarity.Graph()
        reader = planarity.G6ReadIterator(graph)
        with pytest.raises(ValueError, match="null byte"):
            reader.g6_InitReaderWithString(str(self.G6) + "\0")

        reader.g6_FreeReader()

    def test_gp_ReadFromString_rejects_unencodable_input_string(self):
        graph = planarity.Graph()

        with pytest.raises(ValueError, match="encoding") as exc_info:
            graph.gp_Read(str(self.G6) + "\udcff")

        assert isinstance(exc_info.value.__cause__, UnicodeEncodeError)
        assert graph.gp_GetN() == 0

    def test_g6_InitReaderWithString_rejects_unencodable_input_string(self):
        graph = planarity.Graph()
        reader = planarity.G6ReadIterator(graph)
        with pytest.raises(ValueError, match="encoding") as exc_info:
            reader.g6_InitReaderWithFileName(str(self.G6) + "\udcff")

        assert isinstance(exc_info.value.__cause__, UnicodeEncodeError)
        assert graph.gp_GetN() == 0

        reader.g6_FreeReader()
