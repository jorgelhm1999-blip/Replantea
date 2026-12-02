import math
import tempfile
from pathlib import Path
import csv
import unittest
import ezdxf
from motor import Axis,Segment,Result,export,dist,EPS

def pieces():
    q=10/math.sqrt(2)
    return [Segment((10,0),(q,q),math.tan(math.pi/16)),Segment((q,q),(0,10),math.tan(math.pi/16))]

class UnifiedCurveTests(unittest.TestCase):
    def test_fragmented_arc_is_one_curve_with_exact_full_geometry_and_pk(self):
        a=Axis('a','A','0',pieces(),pk0=100)
        for reverse in (False,True):
            if reverse:a.reverse()
            r=Result([a],[])
            self.assertEqual(len(r.curves),1)
            c=r.curves[0]
            self.assertLess(dist(c['pi'],(10,10)),EPS)
            self.assertAlmostEqual(c['r'],10)
            self.assertAlmostEqual(c['length'],5*math.pi)
            self.assertAlmostEqual(c['pk0'],100)
            self.assertAlmostEqual(c['pk1'],100+5*math.pi)
            self.assertEqual(c['vertex'],'V2');self.assertEqual(c['id'],2)
            self.assertEqual([x['id'] for x in r.groups['TANGENTES']],['TE2','TS2'])
            self.assertEqual([x['id'] for x in r.groups['CENTROS DE CURVAS']],['C2'])
            self.assertEqual(len(a.segments),2)

    def test_separate_consecutive_entities_are_unified_without_internal_vertex(self):
        s,t=pieces();a=Axis('a','A','0',[s]);b=Axis('b','B','0',[t])
        for axes in ([a,b],[Axis('b','B','0',[Segment(t.b,t.a,-t.bulge)]),Axis('a','A','0',[Segment(s.b,s.a,-s.bulge)])]):
            r=Result(axes,[])
            self.assertEqual(len(r.curves),1)
            self.assertEqual(len(r.vertices),3)
            self.assertFalse(any(dist((v['x'],v['y']),s.b)<EPS for v in r.vertices))
            self.assertEqual(sum(len(x.segments) for x in axes),2)
            self.assertTrue(r.warnings)

    def test_same_radius_different_center_or_turn_and_separating_line_are_not_joined(self):
        q=math.tan(math.pi/8)
        first=Segment((10,0),(0,10),q)
        second=Segment((0,10),(-10,20),-q)
        self.assertAlmostEqual(first.radius,second.radius)
        r=Result([Axis('a','A','0',[first,second])],[])
        self.assertEqual(len(r.curves),2)
        s,t=pieces()
        r=Result([Axis('a','A','0',[s,Segment(s.b,(50,50)),Segment((50,50),t.a),t])],[])
        self.assertEqual(len(r.curves),2)

    def test_explicit_different_pk_prevents_joining_axes(self):
        s,t=pieces()
        r=Result([Axis('a','A','0',[s]),Axis('b','B','0',[t],pk0=200)],[])
        self.assertEqual(len(r.curves),2)

    def test_v45_has_te45_ts45_c45_in_csv_and_cad_and_source_is_preserved(self):
        doc=ezdxf.new('R2013');doc.units=6
        for n in range(21):doc.modelspace().add_line((100+n*100,0),(150+n*100,0))
        doc.modelspace().add_line((10,-10),(10,0))
        q=10/math.sqrt(2)
        source=doc.modelspace().add_lwpolyline([(10,0,math.tan(math.pi/16)),(q,q,math.tan(math.pi/16)),(0,10,0)],format='xyb')
        from motor import load
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);doc.saveas(tmp/'in.dxf');doc,axes,w=load(tmp/'in.dxf')
            r=Result(axes,w);c=r.curves[0]
            self.assertEqual(c['vertex'],'V45');self.assertEqual(c['id'],45)
            output,summary=export(doc,r,tmp/'out')
            result=ezdxf.readfile(output)
            self.assertFalse(result.audit().errors)
            self.assertEqual(summary['curvas'],1)
            self.assertEqual(len(list(result.modelspace().query('DIMENSION[layer=="RP_RADIOS"]'))),1)
            self.assertEqual(len(list(result.modelspace().query('MULTILEADER'))),2)
            self.assertEqual(list(result.entitydb[source.dxf.handle].get_points('xyb')),list(source.get_points('xyb')))
            with open(tmp/'out/Curvas.csv',encoding='utf-8-sig') as f:row=next(csv.DictReader(f,delimiter=';'))
            self.assertEqual([row[k] for k in ['CURVA','VERTICE','TE','TS']],['C45','V45','TE45','TS45'])

if __name__=='__main__':unittest.main()
