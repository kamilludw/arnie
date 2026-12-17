"""The performance report must reject bad output before comparing speed."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import bench

class Reporting(unittest.TestCase):
    def test_dispersion(self):
        r = bench.stats([2, 4, 4, 3, 99])
        self.assertEqual(r['median_ms'], 4)
        self.assertEqual(r['mad_ms'], 1)
        self.assertEqual(r['samples_ms'], [2,4,4,3,99])

    def test_scaling_input(self):
        s = bench.names(250)
        self.assertEqual(s.count('STAY HERE x'),250)
        self.assertEqual(s.count('STAY HERE _ = x'),250)

    def test_invalid_output_and_status(self):
        for program in ('print(7)', 'print(8);exit(1)', 'import sys;print(8);print(7,file=sys.stderr)'):
            with self.assertRaises(RuntimeError):
                bench.run([sys.executable,'-c',program], b'8\n')

    def test_thresholds(self):
        self.assertFalse(bench.slow(bench.stats([10]*5),bench.stats([11]*5)))
        self.assertFalse(bench.slow(bench.stats([1]*5),bench.stats([1.2]*5)))
        self.assertTrue(bench.slow(bench.stats([10]*5),bench.stats([13]*5)))

    def test_runtime_fixture(self):
        program, result = bench.kernel(3)
        self.assertIn('REPEAT',program)
        n = 1
        for _ in range(3):
            n=(n*48271)%2147483647
        self.assertEqual(result, f'{n}\n'.encode())

    def test_release_has_measurements(self):
        workflow=Path('.github/workflows/bootstrap.yml').read_text()
        self.assertIn('make bench',workflow)
        self.assertIn('upload-artifact',workflow)
        import macos
        self.assertIn('performance',macos.STEPS)

    def test_queue(self):
        import re
        index=Path('milestones/README.md').read_text()
        versions=re.findall(r'^\| \[([0-9.]+)\]',index,re.M)
        self.assertGreaterEqual(len(versions),40)
        self.assertEqual(versions[1],'0.3.1')
        self.assertEqual(versions[46:64],
                         [f'0.23.{i}' for i in range(1,16)] +
                         ['0.24.0','0.25.0','0.26.0'])
        self.assertEqual(versions[-1],'1.0.0')
        self.assertEqual(versions,sorted(set(versions),key=lambda s: tuple(map(int,s.split('.')))))
