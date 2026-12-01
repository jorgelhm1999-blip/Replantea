"""Vértices de replanteo: extremos de ejes y PI; no tangencias interiores."""
import csv
import math
from pathlib import Path
import tempfile
import unittest

import ezdxf
from motor import Axis, Segment, Result, export, dist, EPS


class CurveVertexTests(unittest.TestCase):
    def test_arc_endpoints_are_vertices_even_when_they_are_tangencies(self):
        axis = Axis('a', 'A', '0', [Segment((10, 0), (0, 10), math.tan(math.pi / 8))], pk0=100)
        for reverse in (False, True):
            if reverse:
                axis.reverse()
            result = Result([axis], [])
            self.assertEqual(len(result.vertices), 3)
            self.assertEqual(result.curves[0]['vertex'], 'V2')
            for endpoint, label in [(axis.segments[0].a, 'V1'), (axis.segments[-1].b, 'V3')]:
                loc = next(loc for loc in result.locations if dist(loc['p'], endpoint) < EPS)
                self.assertIn(label, loc['labels'])
                self.assertTrue(any(x.startswith(('TE', 'TS')) for x in loc['labels']))
            self.assertEqual(result.vertices[0]['pks'], [dict(eje='A', pk=100)])
            self.assertAlmostEqual(result.vertices[-1]['pks'][0]['pk'], 100 + axis.length)

    def test_shared_endpoints_have_one_vertex_with_both_axis_stations(self):
        a = Axis('a', 'A', '0', [Segment((0, 0), (10, 0))], pk0=100)
        b = Axis('b', 'B', '0', [Segment((10, 0), (20, 0))], pk0=200)
        for axes in ([a, b], [b, a]):
            result = Result(axes, [])
            self.assertEqual(len(result.vertices), 3)
            shared = next(v for v in result.vertices if dist((v['x'], v['y']), (10, 0)) < EPS)
            self.assertEqual(set(shared['ejes']), {'A', 'B'})
            self.assertEqual({(p['eje'], p['pk']) for p in shared['pks']}, {('A', 110), ('B', 200)})

    def test_closed_axis_has_one_origin_vertex_with_start_and_end_stations(self):
        axis = Axis('a', 'A', '0', [Segment((0, 0), (10, 0)), Segment((10, 0), (0, 0))], closed=True, pk0=25)
        result = Result([axis], [])
        self.assertEqual(len(result.vertices), 1)
        self.assertEqual(result.vertices[0]['pks'], [dict(eje='A', pk=25), dict(eje='A', pk=45)])
        self.assertEqual(result.axis_vertices['a'], [dict(id='V1', p=(0, 0))])

    def test_line_arc_line_has_endpoints_and_pi_without_interior_tangency_vertices(self):
        axis = Axis('a', 'A', '0', [
            Segment((10, -20), (10, 0)),
            Segment((10, 0), (0, 10), math.tan(math.pi / 8)),
            Segment((0, 10), (-20, 10)),
        ])
        for reverse in (False, True):
            if reverse:
                axis.reverse()
            result = Result([axis], [])
            self.assertEqual(len(result.vertices), 3)
            vertex = result.vertices[1]
            self.assertLess(dist((vertex['x'], vertex['y']), (10, 10)), EPS)
            self.assertEqual(result.curves[0]['vertex'], 'V2')
            self.assertEqual(len(result.groups['TANGENTES']), 2)
            for loc in result.locations:
                if any(label.startswith(('TE', 'TS')) for label in loc['labels']):
                    self.assertFalse(any(label.startswith('V') for label in loc['labels']))

    def test_straight_axes_keep_endpoints_but_not_corners_or_crossings(self):
        axes = [
            Axis('a', 'A', '0', [Segment((0, 0), (10, 0)), Segment((10, 0), (10, 10))]),
            Axis('b', 'B', '0', [Segment((5, -5), (5, 5))]),
        ]
        result = Result(axes, [])
        self.assertEqual({(r['x'], r['y']) for r in result.vertices}, {(0, 0), (10, 10), (5, -5), (5, 5)})

    def test_crossing_a_curve_does_not_add_a_vertex(self):
        axes = [
            Axis('a', 'A', '0', [Segment((10, 0), (0, 10), math.tan(math.pi / 8))]),
            Axis('b', 'B', '0', [Segment((0, 5), (20, 5))]),
        ]
        result = Result(axes, [])
        self.assertEqual(len(result.vertices), 5)
        crossing = (math.sqrt(75), 5)
        self.assertFalse(any(dist((r['x'], r['y']), crossing) < EPS for r in result.vertices))
        self.assertEqual(len(result.axis_vertices['b']), 2)

    def test_export_tables_and_csv_match_endpoints_and_pi(self):
        axis = Axis('a', 'A', '0', [
            Segment((10, -20), (10, 0)),
            Segment((10, 0), (0, 10), math.tan(math.pi / 8)),
            Segment((0, 10), (-20, 10)),
        ])
        with tempfile.TemporaryDirectory() as tmp:
            out, summary = export(ezdxf.new(), Result([axis], []), tmp)
            self.assertEqual(summary['vertices'], 3)
            doc = ezdxf.readfile(out)
            self.assertFalse(doc.audit().errors)
            labels = list(doc.modelspace().query('MTEXT[layer=="RP_VERTICES_TXT"]'))
            self.assertEqual([label.text for label in labels], ['V1', 'V2', 'V3'])
            table = doc.modelspace().query('TEXT[layer=="RP_TABLAS_IDS"]')
            self.assertEqual([e.dxf.text for e in table if e.dxf.text.startswith('V')], ['V1', 'V2', 'V3'])
            with open(Path(tmp) / 'Coordenadas.csv', encoding='utf-8-sig') as stream:
                rows = list(csv.DictReader(stream, delimiter=';'))
            self.assertEqual([r['PUNTO'] for r in rows if r['GRUPO'] == 'VÉRTICES'], ['V1', 'V2', 'V3'])


if __name__ == '__main__':
    unittest.main()
