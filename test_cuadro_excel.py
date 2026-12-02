import math,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from motor import Axis,Segment,Result
from cuadro_excel import alignment_rows,write_alignment_workbook

class ExcelTests(unittest.TestCase):
    def test_signed_radii_azimuths_stations_and_final_point(self):
        a=Axis('a','E01','0',[Segment((0,0),(10,0)),Segment((10,0),(20,10),math.tan(math.pi/8))],pk0=50)
        rows=alignment_rows(a)
        self.assertEqual(rows[0],['Rec',50,0,0,'100.0000',0,0,10])
        self.assertEqual(rows[1][0],'Cur');self.assertEqual(rows[1][1],60)
        self.assertAlmostEqual(rows[1][5],-10)
        self.assertEqual(rows[-1][0],'');self.assertEqual(rows[-1][2:4],[20,10])
        self.assertEqual(rows[-1][5:],['','',''])
        self.assertAlmostEqual(rows[-1][1],60+5*math.pi)

    def test_saved_excel_layout_styles_and_merged_curve(self):
        q=10/math.sqrt(2)
        a=Axis('a','Eje & Norte','0',[Segment((10,0),(q,q),math.tan(math.pi/16)),Segment((q,q),(0,10),math.tan(math.pi/16))])
        r=Result([a],[])
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'cuadro.xlsx';write_alignment_workbook(path,r.axes)
            with ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                for name in z.namelist():ET.fromstring(z.read(name))
                ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
                sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
                self.assertEqual(len(sheet.findall('m:sheetData/m:row',ns)),4)
                self.assertEqual(sheet.find('m:mergeCells/m:mergeCell',ns).get('ref'),'A1:H1')
                self.assertEqual(sheet.find('.//m:t',ns).text,'Eje & Norte')
                styles=z.read('xl/styles.xml').decode()
                for color in ['FF4F81BD','FFB8CCE4','FF7BA0CD']:self.assertIn(color,styles)
                self.assertIn('name val="Arial"',styles);self.assertIn('sz val="11"',styles)

if __name__=='__main__':unittest.main()
