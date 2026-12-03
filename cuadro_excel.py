"""Cuadro de alineaciones XLSX, sin dependencias externas en el ejecutable."""
import math
from zipfile import ZipFile, ZIP_DEFLATED
from xml.sax.saxutils import escape

HEADERS = ['Tipo','P.K.','Coord. X','Coord. Y','Azimut','Radio','Parámetro','Longitud']

def alignment_rows(axis):
    from motor import az
    pk=axis.pk0
    rows=[]
    for s in axis.segments:
        radius=-math.copysign(s.radius,s.sweep) if s.center is not None else 0.
        rows.append(['Cur' if s.center is not None else 'Rec',pk,*s.a,
                     az(s.tangent(0)),radius,0.,s.length])
        pk+=s.length
    last=axis.segments[-1]
    rows.append(['',pk,*last.b,az(last.tangent(1)),'','',''])
    return rows

def write_alignment_workbook(path,axes,roundabouts=()):
    """Una hoja con tablas consecutivas; nombres editables, valores numéricos reales."""
    ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    rows=[];merges=[];row=1
    def cell(col,r,value,style):
        ref=f'{chr(65+col)}{r}'
        if isinstance(value,(int,float)):
            if not math.isfinite(value):raise ValueError('Número no finito en cuadro de ejes.')
            return f'<c r="{ref}" s="{style}"><v>{value:.15g}</v></c>'
        return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{escape(str(value))}</t></is></c>'
    def table(title,headers,data,styles):
        nonlocal row
        count=len(headers);last=chr(64+count)
        merges.append(f'<mergeCell ref="A{row}:{last}{row}"/>')
        rows.append(f'<row r="{row}" ht="19" customHeight="1">'+''.join(cell(c,row,title if c==0 else '',1) for c in range(count))+'</row>');row+=1
        rows.append(f'<row r="{row}" ht="20" customHeight="1">'+''.join(cell(c,row,v,2) for c,v in enumerate(headers))+'</row>');row+=1
        for values in data:
            rows.append(f'<row r="{row}" ht="20" customHeight="1">'+''.join(cell(c,row,v,styles[c]) for c,v in enumerate(values))+'</row>');row+=1
        row+=2
    for axis in axes:
        table(axis.name,HEADERS,alignment_rows(axis),[3,4,4,4,5,6,6,4])
    for group in roundabouts:
        table(' / '.join(group['ejes']),['Centro','Coord. X','Coord. Y'],[[group['id'],*group['center']]],[3,6,6])
    sheet=f'<worksheet xmlns="{ns}"><dimension ref="A1:H{max(1,row-3)}"/><sheetViews><sheetView workbookViewId="0" showGridLines="0"/></sheetViews><sheetFormatPr defaultRowHeight="20"/><cols><col min="1" max="8" width="17" customWidth="1"/></cols><sheetData>'+''.join(rows)+f'</sheetData><mergeCells count="{len(merges)}">'+''.join(merges)+'</mergeCells><printOptions horizontalCentered="1"/><pageMargins left="0.25" right="0.25" top="0.3" bottom="0.3" header="0.1" footer="0.1"/><pageSetup paperSize="9" orientation="landscape" fitToWidth="1" fitToHeight="0"/></worksheet>'
    if not merges:sheet=sheet.replace('<mergeCells count="0"></mergeCells>','')
    border='<left style="dotted"><color rgb="FF939393"/></left><right style="dotted"><color rgb="FF939393"/></right><top style="thin"><color rgb="FF7BA0CD"/></top><bottom style="thin"><color rgb="FF7BA0CD"/></bottom><diagonal/>'
    xfs=['<xf fontId="0" fillId="0" borderId="0" numFmtId="0" xfId="0"/>']
    for font,fill,num,align in [(1,2,0,'center'),(2,3,0,'center'),(0,0,0,'center'),(0,0,165,'right'),(0,0,166,'right'),(0,0,164,'right')]:
        xfs.append(f'<xf fontId="{font}" fillId="{fill}" borderId="1" numFmtId="{num}" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyNumberFormat="1" applyAlignment="1"><alignment horizontal="{align}" vertical="center"/></xf>')
    styles=f'<styleSheet xmlns="{ns}"><numFmts count="3"><numFmt numFmtId="164" formatCode="[$-es-ES]#,##0.000"/><numFmt numFmtId="165" formatCode="[$-es-ES]#,##0.00"/><numFmt numFmtId="166" formatCode="[$-es-ES]#,##0.0000"/></numFmts><fonts count="3"><font><sz val="11"/><name val="Arial"/><color rgb="FF000000"/></font><font><b/><sz val="11"/><name val="Arial"/><color rgb="FFFFFFFF"/></font><font><b/><sz val="11"/><name val="Arial"/><color rgb="FF000000"/></font></fonts><fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF4F81BD"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFB8CCE4"/></patternFill></fill></fills><borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border>{border}</border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="7">'+''.join(xfs)+'</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'
    types='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>'
    relns='http://schemas.openxmlformats.org/package/2006/relationships'
    with ZipFile(path,'w',ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',types)
        z.writestr('_rels/.rels',f'<Relationships xmlns="{relns}"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml',f'<workbook xmlns="{ns}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Cuadro de ejes" sheetId="1" r:id="rId1"/></sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels',f'<Relationships xmlns="{relns}"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr('xl/styles.xml',styles);z.writestr('xl/worksheets/sheet1.xml',sheet)
