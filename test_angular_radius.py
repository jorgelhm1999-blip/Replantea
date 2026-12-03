import math,tempfile,unittest
from pathlib import Path
import ezdxf
from motor import Axis,Segment,Result,export,dist,EPS,PROFILES
from anotaciones import tangent_geometry

class AngularRadiusTests(unittest.TestCase):
    def test_radius_is_capped_and_small_dimensions_keep_previous_rule(self):
        for r,expected in [(5,9),(10,12.5),(20,25),(30,25),(1000,25)]:
            a=Axis('a','A','0',[Segment((r,0),(0,r),math.tan(math.pi/8))])
            for reverse in (False,True):
                if reverse:a.reverse()
                curve=Result([a],[]).curves[0]
                pi,_,_,base=tangent_geometry(curve)
                self.assertAlmostEqual((base-pi).magnitude,expected)
                self.assertAlmostEqual(curve['r'],r)

    def test_actual_dxf_dimension_arc_is_25_and_angle_and_radial_measure_stay_exact(self):
        radius=832.833;sweep=(200-176.2272)*math.pi/200
        axis=Axis('a','A','0',[Segment((radius,0),(radius*math.cos(sweep),radius*math.sin(sweep)),math.tan(sweep/4))])
        for scale in PROFILES:
            with self.subTest(scale=scale),tempfile.TemporaryDirectory() as tmp:
                original=axis.segments[0]
                out,_=export(ezdxf.new('R2013'),Result([axis],[]),tmp,scale=scale)
                cad=ezdxf.readfile(out)
                angular=next(iter(cad.modelspace().query('DIMENSION[layer=="RP_ANGULOS"]')))
                radial=next(iter(cad.modelspace().query('DIMENSION[layer=="RP_RADIOS"]')))
                arcs=list(cad.blocks[angular.dxf.geometry].query('ARC'))
                self.assertTrue(arcs)
                self.assertTrue(all(abs(arc.dxf.radius-25)<EPS for arc in arcs))
                self.assertAlmostEqual(angular.get_measurement()*10/9,176.2272,places=7)
                self.assertAlmostEqual(radial.get_measurement(),radius,places=7)
                self.assertEqual(angular.dxf.text,'176,2272g')
                self.assertIs(axis.segments[0],original)
                self.assertFalse(cad.audit().errors)

if __name__=='__main__':unittest.main()
