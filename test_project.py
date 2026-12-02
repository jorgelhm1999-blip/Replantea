"""Persistencia e importación con dibujos sintéticos y archivos portátiles."""
import copy
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ezdxf
from motor import load, Result, export, dist, EPS
from proyecto import (save_project, open_project, axis_record, state_key, append_axes,
                      geometry_key, import_candidates, remap_offsets)


def drawing(path, offset=0):
    doc = ezdxf.new('R2013')
    doc.units = 6
    doc.modelspace().add_lwpolyline([(offset+100, 200, 0), (offset+110, 200, math.tan(math.pi/8)),
                                    (offset+120, 210, 0)], format='xyb')
    doc.modelspace().add_line((offset+140, 200), (offset+180, 200))
    doc.modelspace().add_text('Contexto CAD conservado')
    doc.saveas(path)
    return load(path)


def state(axes):
    return dict(scale='1:1000', show_centers=True, transition_short=4.2, transition_long=25.,
                view_scale=2.3, view_origin=(89.25, 235.7), label_overrides={'V1': (92.5, 194.3)},
                highlighted_axes=[axes[0].handle], sources=['C:/proyecto/origen.dwg'], show_issues=True)


class ProjectTests(unittest.TestCase):
    def test_legacy_replantea_project_keeps_geometry_order_and_hidden_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc, axes, notes = drawing(tmp/'in.dxf')
            axes.reverse();axes[0].reverse();axes[0].name='Eje guardado'
            settings = state(axes)
            legacy = save_project(tmp/'antiguo.replantea.json',doc,axes,notes,settings)
            data = json.loads(legacy.read_text())
            data['format']='ReplanteaProject';data['app_version']='0.9.2'
            legacy.write_text(json.dumps(data))
            restored, recovered, warnings, view = open_project(legacy)
            self.assertEqual(state_key(recovered,view),state_key(axes,settings))
            saved=save_project(tmp/'nuevo.peka.json',restored,recovered,warnings,view)
            self.assertEqual(json.loads(saved.read_text())['format'],'PekaProject')
            self.assertEqual(state_key(open_project(saved)[1],open_project(saved)[3]),state_key(axes,settings))

    def test_thirty_reordered_axes_keep_configuration_and_numbering_after_append(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = ezdxf.new('R2013');source.units = 6
            for index in range(30):
                source.modelspace().add_line((index*100, 0), (index*100+50, 0))
            source.saveas(tmp/'treinta.dxf')
            doc, axes, notes = load(tmp/'treinta.dxf')
            axes = axes[::2]+axes[1::2][::-1]
            for index, axis in enumerate(axes):
                axis.name = f'Vial {index+1}'
                axis.pk0 = index*25.5
                if index%3 == 0:axis.reverse()
            expected = [axis_record(a) for a in axes]
            before = Result(axes, [])
            path = save_project(tmp/'p.peka.json', doc, axes, notes, state(axes))
            restored, recovered, _, _ = open_project(path)
            other, incoming, _ = drawing(tmp/'extras.dxf', 5000)
            merged, combined, added, _ = append_axes(restored, recovered, other, incoming, [a.handle for a in incoming])
            self.assertEqual(len(added), 2)
            self.assertEqual([axis_record(a) for a in combined[:30]], expected)
            after = Result(combined, [])
            self.assertEqual([(v['id'], v['x'], v['y']) for v in after.vertices[:60]],
                             [(v['id'], v['x'], v['y']) for v in before.vertices])
            self.assertFalse(merged.audit().errors)

    def test_roundtrip_is_portable_and_keeps_all_working_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc, axes, warnings = drawing(tmp/'origen.dxf')
            axes.reverse()
            axes[0].name = 'Acceso norte'
            axes[0].pk0 = 105.75
            axes[0].reverse()
            axes[1].selected = False
            axes[1].roundabout = True
            settings = state(axes)
            signature = state_key(axes, settings)
            path = save_project(tmp/'avance.peka.json', doc, axes, warnings, settings)
            (tmp/'origen.dxf').unlink()
            restored, recovered, notes, view = open_project(path)
            self.assertEqual(state_key(recovered, view), signature)
            self.assertEqual([axis_record(a) for a in recovered], json.loads(json.dumps([axis_record(a) for a in axes])))
            self.assertEqual(notes, warnings)
            self.assertEqual(len(restored.modelspace()), len(doc.modelspace()))
            self.assertEqual(next(iter(restored.modelspace().query('TEXT'))).dxf.text, 'Contexto CAD conservado')
            output, summary = export(restored, Result(recovered, notes), tmp/'salida')
            self.assertEqual(summary['ejes'], 1)
            self.assertFalse(ezdxf.readfile(output).audit().errors)

    def test_all_axes_can_be_disabled_and_restored(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc, axes, notes = drawing(tmp/'in.dxf')
            for axis in axes:
                axis.selected = False
            path = save_project(tmp/'p.peka.json', doc, axes, notes, state(axes))
            self.assertTrue(all(not a.selected for a in open_project(path)[1]))

    def test_failed_replace_leaves_previous_project_intact_and_cleans_temp(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc, axes, notes = drawing(tmp/'in.dxf')
            path = save_project(tmp/'p.peka.json', doc, axes, notes, state(axes))
            before = path.read_bytes()
            axes[0].name = 'Cambios'
            with patch('proyecto.os.replace', side_effect=OSError('Disco no disponible')):
                with self.assertRaises(OSError):
                    save_project(path, doc, axes, notes, state(axes))
            self.assertEqual(path.read_bytes(), before)
            self.assertFalse(list(tmp.glob('.*.tmp')))

    def test_invalid_state_does_not_overwrite_previous_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc, axes, notes = drawing(tmp/'in.dxf')
            path = save_project(tmp/'p.peka.json', doc, axes, notes, state(axes))
            before = path.read_bytes()
            for key, value in [('scale', '1:999'), ('view_scale', 0), ('transition_long', -1),
                               ('view_origin', [float('nan'), 0]), ('show_centers', 'Sí')]:
                settings = state(axes)
                settings[key] = value
                with self.subTest(key=key), self.assertRaises(ValueError):
                    save_project(path, doc, axes, notes, settings)
                self.assertEqual(path.read_bytes(), before)

    def test_invalid_or_future_project_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc, axes, notes = drawing(tmp/'in.dxf')
            path = save_project(tmp/'p.peka.json', doc, axes, notes, state(axes))
            baseline = json.loads(path.read_text())
            variants = []
            future = copy.deepcopy(baseline);future['schema_version'] = 999;variants.append(future)
            boolean = copy.deepcopy(baseline);boolean['schema_version'] = True;variants.append(boolean)
            duplicate = copy.deepcopy(baseline);duplicate['axes'].append(duplicate['axes'][0]);variants.append(duplicate)
            missing = copy.deepcopy(baseline);missing['axes'][0]['handle'] = 'MISSING';variants.append(missing)
            nan = copy.deepcopy(baseline);nan['axes'][0]['pk0'] = float('nan');variants.append(nan)
            variants.extend([[], {}, [{'handle': axes[0].handle}], {'format': 'Other'}])
            for index, variant in enumerate(variants):
                path.write_text(json.dumps(variant))
                with self.subTest(index=index), self.assertRaises(ValueError):
                    open_project(path)


class AppendTests(unittest.TestCase):
    def test_only_chosen_entities_are_added_at_end_with_unique_handles_and_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc, axes, notes = drawing(tmp/'original.dxf')
            other, incoming, _ = drawing(tmp/'nuevo.dxf', offset=1000)
            axes.reverse();axes[0].name = 'Principal';axes[0].pk0 = 38.5;axes[0].reverse()
            axes[1].roundabout = True;axes[1].selected = False
            before = [axis_record(a) for a in axes]
            self.assertEqual({a.handle for a in axes}, {a.handle for a in incoming})
            target, combined, added, skipped = append_axes(doc, axes, other, incoming, [incoming[0].handle])
            self.assertEqual([axis_record(a) for a in combined[:2]], before)
            self.assertEqual([axis_record(a) for a in axes], before)
            self.assertEqual(len(combined), 3)
            self.assertEqual(len(added), 1)
            self.assertEqual(skipped, 0)
            self.assertEqual(len({a.handle for a in combined}), 3)
            self.assertEqual(len({a.name for a in combined}), 3)
            self.assertEqual(len(target.modelspace()), len(doc.modelspace())+1)
            self.assertEqual(len(list(target.modelspace().query('TEXT'))), 1)
            self.assertFalse(target.audit().errors)
            self.assertEqual(geometry_key(combined[-1]), geometry_key(incoming[0]))
            path = save_project(tmp/'p.peka.json', target, combined, notes, state(combined))
            restored, recovered, _, _ = open_project(path)
            self.assertEqual([axis_record(a) for a in recovered], json.loads(json.dumps([axis_record(a) for a in combined])))
            output, _ = export(restored, Result(recovered, []), tmp/'out')
            self.assertFalse(ezdxf.readfile(output).audit().errors)
            for axis in recovered:
                self.assertIsNotNone(restored.entitydb.get(axis.handle))

    def test_duplicate_geometry_is_skipped_even_when_reversed(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc, axes, _ = drawing(tmp/'a.dxf')
            other, incoming, _ = drawing(tmp/'b.dxf')
            incoming[0].reverse();incoming[1].reverse()
            self.assertTrue(all(duplicate for _, duplicate in import_candidates(axes, incoming)))
            target, combined, added, skipped = append_axes(doc, axes, other, incoming, [a.handle for a in incoming])
            self.assertFalse(added)
            self.assertEqual(skipped, 2)
            self.assertEqual(len(combined), 2)
            self.assertEqual(len(target.modelspace()), len(doc.modelspace()))

    def test_cyclic_closed_duplicate_and_new_geometry_are_distinguished(self):
        from motor import Axis, Segment
        points = [(0, 0), (10, 0), (10, 10), (0, 10)]
        segments = [Segment(p, points[(i+1)%4]) for i, p in enumerate(points)]
        a = Axis('a', 'A', '0', segments, closed=True)
        b = copy.deepcopy(a);b.segments = b.segments[2:]+b.segments[:2];b.reverse()
        self.assertEqual(geometry_key(a), geometry_key(b))
        b.closed = False
        self.assertNotEqual(geometry_key(a), geometry_key(b))

    def test_unit_mismatch_and_invalid_selection_leave_inputs_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            doc, axes, _ = drawing(tmp/'a.dxf')
            other, incoming, _ = drawing(tmp/'b.dxf', 1000)
            before = [axis_record(a) for a in axes]
            other.units = 4
            with self.assertRaisesRegex(ValueError, 'unidades diferentes'):
                append_axes(doc, axes, other, incoming, [incoming[0].handle])
            other.units = 6
            with self.assertRaisesRegex(ValueError, 'selección'):
                append_axes(doc, axes, other, incoming, ['MISSING'])
            self.assertEqual([axis_record(a) for a in axes], before)
            self.assertEqual(len(doc.modelspace()), 3)

    def test_manual_label_position_survives_new_shared_tangency_label(self):
        from motor import Axis, Segment
        existing = Axis('a', 'A', '0', [Segment((0, 0), (10, 0))])
        curve = Axis('b', 'B', '0', [Segment((10, 0), (20, 10), math.tan(math.pi/8))])
        old = Result([existing], [])
        new = Result([existing, curve], [])
        moved = remap_offsets(old, new, {'V2': (22, -15)})
        key = '='.join(next(loc for loc in new.locations if dist(loc['p'], (10, 0)) < EPS)['labels'])
        self.assertIn('TE3', key)
        self.assertEqual(moved[key], (22, -15))


if __name__ == '__main__':
    unittest.main()
