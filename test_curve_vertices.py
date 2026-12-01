"""El vértice de replanteo es el PI de una curva, nunca su TE/TS."""
import csv
import math
from pathlib import Path
import tempfile
import unittest

import ezdxf
from motor import Axis, Segment, Result, export, dist, EPS


class CurveVertexTests(unittest.TestCase):
    def test_line_arc_line_has_one_pi_and_no_vertex_at_either_tangency(self):
        axis = Axis('a', 'A', '0', [
            Segment((10, -20), (10, 0)),
            Segment((10, 0), (0, 10), math.tan(math.pi / 8)),
            Segment((0, 10), (-20, 10)),
        ])
        for reverse in (False, True):
            if reverse:
                axis.reverse()
            result = Result([axis], [])
            self.assertEqual(len(result.vertices), 1)
            vertex = result.vertices[0]
            self.assertLess(dist((vertex['x'], vertex['y']), (10, 10)), EPS)
            self.assertEqual(result.curves[0]['vertex'], 'V1')
            self.assertEqual(len(result.groups['TANGENTES']), 2)
            for loc in result.locations:
                if any(label.startswith(('TE', 'TS')) for label in loc['labels']):
                    self.assertFalse(any(label.startswith('V') for label in loc['labels']))

    def test_straight_endpoints_corners_and_intersections_are_not_vertices(self):
        axes = [
            Axis('a', 'A', '0', [Segment((0, 0), (10, 0)), Segment((10, 0), (10, 10))]),
            Axis('b', 'B', '0', [Segment((5, -5), (5, 5))]),
        ]
        self.assertEqual(Result(axes, []).vertices, [])

    def test_crossing_a_curve_does_not_add_a_vertex(self):
        axes = [
            Axis('a', 'A', '0', [Segment((10, 0), (0, 10), math.tan(math.pi / 8))]),
            Axis('b', 'B', '0', [Segment((0, 5), (20, 5))]),
        ]
        result = Result(axes, [])
        self.assertEqual(len(result.vertices), 1)
        self.assertEqual(result.vertices[0]['ejes'], ['A'])
        self.assertEqual(result.axis_vertices['b'], [])

    def test_export_tables_and_csv_match_the_single_curve_vertex(self):
        axis = Axis('a', 'A', '0', [
            Segment((10, -20), (10, 0)),
            Segment((10, 0), (0, 10), math.tan(math.pi / 8)),
            Segment((0, 10), (-20, 10)),
        ])
        with tempfile.TemporaryDirectory() as tmp:
            out, summary = export(ezdxf.new(), Result([axis], []), tmp)
            self.assertEqual(summary['vertices'], 1)
            doc = ezdxf.readfile(out)
            self.assertFalse(doc.audit().errors)
            labels = list(doc.modelspace().query('MTEXT[layer=="RP_VERTICES_TXT"]'))
            self.assertEqual([label.text for label in labels], ['V1'])
            table = doc.modelspace().query('TEXT[layer=="RP_TABLAS_IDS"]')
            self.assertEqual([e.dxf.text for e in table if e.dxf.text.startswith('V')], ['V1'])
            with open(Path(tmp) / 'Coordenadas.csv', encoding='utf-8-sig') as stream:
                rows = list(csv.DictReader(stream, delimiter=';'))
            self.assertEqual([r['PUNTO'] for r in rows if r['GRUPO'] == 'VÉRTICES'], ['V1'])


if __name__ == '__main__':
    unittest.main()
