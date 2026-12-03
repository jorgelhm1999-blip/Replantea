import math,tempfile,unittest,csv
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import ezdxf
from motor import Axis,Segment,Result,export

def circle_axes(center=(0,0),radius=10,prefix='G'):
    x,y=center;points=[(x+radius,y),(x,y+radius),(x-radius,y),(x,y-radius)]
    return [Axis(prefix+str(i),prefix+str(i),'0',[Segment(p,points[(i+1)%4],math.tan(math.pi/8))],roundabout=True) for i,p in enumerate(points)]

class RoundaboutCenterTests(unittest.TestCase):
    def test_fragmented_and_concentric_marked_axes_share_one_center(self):
        axes=circle_axes()+circle_axes(radius=20,prefix='OUT')
        r=Result(axes,[])
        self.assertEqual(len(r.roundabouts),1)
        self.assertEqual(len(r.groups['CENTROS DE CURVAS']),1)
        self.assertEqual(len(r.groups['CENTROS DE CURVAS'][0]['ejes']),8)
        self.assertEqual(r.groups['TANGENTES'],[]);self.assertEqual(r.vertices,[]);self.assertEqual(r.curves,[])
        axes.reverse()
        for axis in axes:axis.reverse()
        self.assertEqual(len(Result(axes,[]).groups['CENTROS DE CURVAS']),1)

    def test_different_roundabouts_have_distinct_centers(self):
        axes=circle_axes()+circle_axes(center=(200,100),prefix='H')
        r=Result(axes,[])
        self.assertEqual([(g['id'],g['center']) for g in r.roundabouts],[('C1',(0.,0.)),('C2',(200.,100.))])

    def test_non_circular_marked_axis_is_rejected(self):
        q=math.tan(math.pi/8)
        axis=Axis('bad','NO CIRCULAR','0',[Segment((10,0),(0,10),q),Segment((0,10),(-10,20),-q)],roundabout=True)
        with self.assertRaisesRegex(ValueError,'no comparten un centro'):Result([axis],[])

    def test_marked_straight_axis_never_invents_center(self):
        r=Result([Axis('a','RECTA','0',[Segment((0,0),(10,0))],roundabout=True)],[])
        self.assertEqual(r.rows,[]);self.assertEqual(r.roundabouts,[]);self.assertTrue(r.warnings)

    def test_exports_contain_only_center_and_keep_cad_source_and_access(self):
        doc=ezdxf.new('R2013');doc.units=6;source=doc.modelspace().add_circle((428000,4476000),10)
        axes=circle_axes(center=(428000,4476000))
        # Los handles de los ejes sintéticos no se usan para modificar el CAD.
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp);r=Result(axes,[]);output,_=export(doc,r,path)
            cad=ezdxf.readfile(output)
            self.assertEqual(cad.entitydb[source.dxf.handle].dxf.radius,10)
            self.assertEqual(len(list(cad.modelspace().query('MTEXT[layer=="RP_CENTROS_TXT"]'))),1)
            self.assertEqual(len(list(cad.modelspace().query('CIRCLE[layer=="RP_CENTROS"]'))),1)
            for layer in ['RP_PK','RP_TRANSICIONES','RP_EJES_NOMBRES','RP_TANGENCIAS_TXT','RP_VERTICES_TXT']:
                self.assertEqual(list(cad.modelspace().query(f'*[layer=="{layer}"]')),[])
            self.assertEqual(list(cad.modelspace().query('DIMENSION MULTILEADER')),[])
            self.assertFalse(cad.audit().errors)
            with open(path/'Coordenadas.csv',encoding='utf-8-sig') as f:rows=list(csv.DictReader(f,delimiter=';'))
            self.assertEqual(len(rows),1);self.assertEqual(rows[0]['PUNTO'],'C1')
            with ZipFile(path/'Cuadro_de_ejes.xlsx') as z:
                ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
                texts=[e.text for e in sheet.findall('.//m:t',ns) if e.text is not None]
                self.assertEqual(texts[1:4],['Centro','Coord. X','Coord. Y'])
                self.assertEqual(texts.count('C1'),1)
                self.assertNotIn('Azimut',texts);self.assertNotIn('Radio',texts);self.assertNotIn('P.K.',texts)
            access=Axis('access','ACCESO','0',[Segment((428020,4476000),(428100,4476000))])
            mixed=Result(axes+[access],[])
            self.assertEqual(len(mixed.vertices),2);self.assertTrue(all(v['ejes']==['ACCESO'] for v in mixed.vertices))

if __name__=='__main__':unittest.main()
