'''
Test suite for import_export_data.py
Covers: parse_baselight, parse_xytech, match_paths, build_frame_ranges, write_output
'''
import csv
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from unittest.mock import patch, mock_open

import import_export_data as main


# ---------------------------------------------------------------------------
# parse_baselight
# ---------------------------------------------------------------------------
class TestParseBaselight(unittest.TestCase):

    def _run(self, content):
        with patch('builtins.open', mock_open(read_data=content)):
            return main.parse_baselight('dummy.txt')

    def test_single_line(self):
        paths, frames = self._run('/baselightfilesystem1/Show/reel1/partA/1920x1080 37 38 39\n')
        self.assertEqual(paths, ['/baselightfilesystem1/Show/reel1/partA/1920x1080'])
        self.assertEqual(frames, [[37, 38, 39]])

    def test_frames_are_integers(self):
        _, frames = self._run('/baselightfilesystem1/Show/reel1/partA/1920x1080 10 20 30\n')
        self.assertIsInstance(frames[0][0], int)

    def test_multiple_lines(self):
        content = (
            '/baselightfilesystem1/Show/reel1/partA/1920x1080 1 2 3\n'
            '/baselightfilesystem1/Show/reel2/partB/1920x1080 5 6 7\n'
        )
        paths, frames = self._run(content)
        self.assertEqual(len(paths), 2)
        self.assertEqual(len(frames), 2)

    def test_short_line_is_skipped(self):
        paths, frames = self._run('/baselightfilesystem1/Show/reel1\n')
        self.assertEqual(paths, [])
        self.assertEqual(frames, [])

    def test_empty_file(self):
        paths, frames = self._run('')
        self.assertEqual(paths, [])
        self.assertEqual(frames, [])


# ---------------------------------------------------------------------------
# parse_xytech
# ---------------------------------------------------------------------------
class TestParseXytech(unittest.TestCase):

    def _run(self, content):
        with patch('builtins.open', mock_open(read_data=content)):
            return main.parse_xytech('dummy.txt')

    def test_hpsans_line_is_added(self):
        result = self._run('/hpsans13/production/Show/reel1/partA/1920x1080\n')
        self.assertIn('Show/reel1/partA/1920x1080', result)
        self.assertEqual(result['Show/reel1/partA/1920x1080'], '/hpsans13/production/Show/reel1/partA/1920x1080')

    def test_non_hpsans_line_is_ignored(self):
        result = self._run('Xytech Workorder 1234\nsome/other/path\n')
        self.assertEqual(result, {})

    def test_multiple_entries(self):
        content = (
            '/hpsans13/production/Show/reel1/partA/1920x1080\n'
            '/hpsans13/production/Show/reel2/partB/1920x1080\n'
        )
        result = self._run(content)
        self.assertEqual(len(result), 2)

    def test_empty_file(self):
        self.assertEqual(self._run(''), {})


# ---------------------------------------------------------------------------
# match_paths
# ---------------------------------------------------------------------------
class TestMatchPaths(unittest.TestCase):

    def setUp(self):
        self.xytech_map = {
            'Show/reel1/partA/1920x1080': '/hpsans13/production/Show/reel1/partA/1920x1080',
            'Show/reel2/partB/1920x1080': '/hpsans13/production/Show/reel2/partB/1920x1080',
        }

    def test_match_found(self):
        paths = ['/baselightfilesystem1/Show/reel1/partA/1920x1080']
        result = main.match_paths(paths, self.xytech_map)
        self.assertEqual(result, ['/hpsans13/production/Show/reel1/partA/1920x1080'])

    def test_no_match_returns_none(self):
        paths = ['/baselightfilesystem1/Show/reel99/partZ/1920x1080']
        result = main.match_paths(paths, self.xytech_map)
        self.assertEqual(result, [None])

    def test_mixed_match_and_none(self):
        paths = [
            '/baselightfilesystem1/Show/reel1/partA/1920x1080',
            '/baselightfilesystem1/Show/reel99/partZ/1920x1080',
        ]
        result = main.match_paths(paths, self.xytech_map)
        self.assertEqual(result[0], '/hpsans13/production/Show/reel1/partA/1920x1080')
        self.assertIsNone(result[1])

    def test_empty_input(self):
        self.assertEqual(main.match_paths([], self.xytech_map), [])


# ---------------------------------------------------------------------------
# build_frame_ranges
# ---------------------------------------------------------------------------
class TestBuildFrameRanges(unittest.TestCase):

    def test_empty(self):
        self.assertEqual(main.build_frame_ranges([]), [])

    def test_single_frame(self):
        self.assertEqual(main.build_frame_ranges([5]), ['5'])

    def test_frame_zero(self):
        self.assertEqual(main.build_frame_ranges([0]), ['0'])

    def test_consecutive_frames(self):
        self.assertEqual(main.build_frame_ranges([1, 2, 3]), ['1-3'])

    def test_non_consecutive_frames(self):
        self.assertEqual(main.build_frame_ranges([1, 3, 5]), ['1', '3', '5'])

    def test_mixed_ranges(self):
        self.assertEqual(main.build_frame_ranges([1, 2, 3, 5, 6, 8]), ['1-3', '5-6', '8'])

    def test_consecutive_starting_at_zero(self):
        self.assertEqual(main.build_frame_ranges([0, 1, 2]), ['0-2'])

    def test_single_gap(self):
        self.assertEqual(main.build_frame_ranges([10, 11, 13]), ['10-11', '13'])


# ---------------------------------------------------------------------------
# write_output
# ---------------------------------------------------------------------------
class TestWriteOutput(unittest.TestCase):

    def _read_csv(self, path):
        with open(path, encoding='utf-8') as f:
            return list(csv.reader(f))

    def test_writes_correct_rows(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            tmp_path = tmp.name
        try:
            matched = ['/hpsans13/production/Show/reel1/partA/1920x1080']
            frames = [[1, 2, 3, 5]]
            main.write_output(tmp_path, matched, frames)
            rows = self._read_csv(tmp_path)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0], ['/hpsans13/production/Show/reel1/partA/1920x1080', '1-3'])
            self.assertEqual(rows[1], ['/hpsans13/production/Show/reel1/partA/1920x1080', '5'])
        finally:
            os.unlink(tmp_path)

    def test_none_paths_are_skipped(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            tmp_path = tmp.name
        try:
            matched = [None, '/hpsans13/production/Show/reel1/partA/1920x1080']
            frames = [[1, 2], [10, 11]]
            with patch('builtins.print') as mock_print:
                main.write_output(tmp_path, matched, frames)
                mock_print.assert_called_once()  # warning should be printed
            rows = self._read_csv(tmp_path)
            self.assertEqual(len(rows), 1)  # only the non-None path
            self.assertEqual(rows[0][0], '/hpsans13/production/Show/reel1/partA/1920x1080')
        finally:
            os.unlink(tmp_path)

    def test_all_none_produces_empty_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            tmp_path = tmp.name
        try:
            with patch('builtins.print'):
                main.write_output(tmp_path, [None, None], [[1], [2]])
            rows = self._read_csv(tmp_path)
            self.assertEqual(rows, [])
        finally:
            os.unlink(tmp_path)

    def test_empty_input(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as tmp:
            tmp_path = tmp.name
        try:
            main.write_output(tmp_path, [], [])
            self.assertEqual(self._read_csv(tmp_path), [])
        finally:
            os.unlink(tmp_path)


if __name__ == '__main__':
    unittest.main()
