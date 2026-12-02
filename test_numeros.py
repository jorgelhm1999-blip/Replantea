import math,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import ezdxf
from motor import Axis,Segment,Result,export,format_pk
from numeros import numero_es

class NumberPresentationTests(unittest.TestCase):
    def test_grouping_decimal_sign_rounding_and_pk(self):
        for value,decimals,expected in [(1234.56,2,'1.234,56'),(4476566.63,3,'4.476.566,630'),
                (-13750.5,3,'-13.750,500'),(-0.00001,3,'0,000'),(999.9996,3,'1.000,000')]:
            self.assertEqual(numero_es(value,decimals),expected)
        self.assertEqual(format_pk(1234.567),'1+234,567')
        self.assertEqual(format_pk(999.9996),'1+000,000')

    def test_cad_tables_dimensions_leaders_and_distances_are_consistent(self):
        with tempfile.TemporaryDirectory() as tmp:
            doc=ezdxf.new('R2013');doc.units=6
            original=doc.modelspace().add_text('Texto original 12.75')
            axis=Axis('a','E01','0',[Segment((10000,0),(0,10000),math.tan(math.pi/8))])
            output,_=export(doc,Result([axis],[]),tmp)
            saved=ezdxf.readfile(output)
            self.assertEqual(saved.entitydb[original.dxf.handle].dxf.text,'Texto original 12.75')
            table=[e.dxf.text for e in saved.modelspace().query('TEXT[layer=="RP_TABLAS"]')]
            self.assertIn('10.000,000',table)
            dims=list(saved.modelspace().query('DIMENSION'))
            self.assertEqual({d.dxf.text for d in dims},{'R10.000,000','100,0000g'})
            self.assertEqual([d.get_measurement() for d in dims],[10000.,90.])
            content=[e.text for d in dims for e in saved.blocks[d.dxf.geometry].query('MTEXT')]
            self.assertEqual(set(content),{'R10.000,000','100,0000g'})
            leaders=[e.context.mtext.default_content for e in saved.modelspace().query('MULTILEADER')]
            self.assertEqual(set(leaders),{'TE=10.000,00','TS=10.000,00'})
            self.assertTrue(all(',' in e.text for e in saved.modelspace().query('MTEXT[layer=="03_RVI_REP_DIST_VERTICES_TXT"]')))
            self.assertFalse(saved.audit().errors)

    def test_excel_azimuth_is_numeric_and_all_decimal_formats_are_spanish(self):
        from cuadro_excel import write_alignment_workbook
        a=Axis('a','E01','0',[Segment((428489.37,4476566.63),(428499.37,4476566.63))])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'out.xlsx';write_alignment_workbook(p,[a])
            with ZipFile(p) as z:
                ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
                az=sheet.find(".//m:c[@r='E3']",ns)
                self.assertIsNone(az.get('t'))
                self.assertEqual(float(az.find('m:v',ns).text),100.)
                styles=ET.fromstring(z.read('xl/styles.xml'))
                formats=styles.findall('m:numFmts/m:numFmt',ns)
                self.assertEqual(len(formats),3)
                self.assertTrue(all('[$-es-ES]' in f.get('formatCode') for f in formats))

if __name__=='__main__':unittest.main()
