"""Proyectos portátiles de Peka e importación incremental de ejes CAD."""
import copy
import io
import json
import math
import os
from pathlib import Path
import tempfile

import ezdxf
from ezdxf.addons import Importer
from motor import Axis, Segment, PROFILES, EPS, dist

FORMAT = 'PekaProject'
SCHEMA_VERSION = 1


def axis_record(axis):
    return dict(handle=axis.handle, name=axis.name, layer=axis.layer,
                closed=axis.closed, selected=axis.selected, pk0=float(axis.pk0),
                roundabout=axis.roundabout,
                segments=[dict(a=[float(v) for v in s.a], b=[float(v) for v in s.b], bulge=float(s.bulge)) for s in axis.segments])


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('El proyecto contiene un número no válido.')
    return float(value)


def point(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError('El proyecto contiene una coordenada XY no válida.')
    return tuple(number(v) for v in value)


def flag(record, key):
    value = record[key]
    if type(value) is not bool:
        raise ValueError(f'El campo {key} no es booleano.')
    return value


def validate_state(state, axes):
    """Valida también al guardar: un error no sustituye el proyecto anterior."""
    if state['scale'] not in PROFILES:
        raise ValueError('Escala de proyecto no admitida.')
    for key in ('transition_short', 'transition_long', 'view_scale'):
        if number(state[key]) <= 0:
            raise ValueError('Las longitudes y la escala de vista deben ser positivas.')
    point(state['view_origin'])
    flag(state, 'show_centers')
    if 'show_issues' in state:
        flag(state, 'show_issues')
    if not isinstance(state['label_overrides'], dict):
        raise ValueError('Posiciones de etiquetas no válidas.')
    for key, value in state['label_overrides'].items():
        if not isinstance(key, str):
            raise ValueError('Identificador de etiqueta no válido.')
        point(value)
    handles = {a.handle for a in axes}
    selected = state.get('highlighted_axes', [])
    if not isinstance(selected, list) or not all(isinstance(h, str) and h in handles for h in selected):
        raise ValueError('Selección de ejes no válida.')
    if not isinstance(state.get('sources', []), list) or not all(isinstance(s, str) for s in state.get('sources', [])):
        raise ValueError('Lista de archivos de origen no válida.')


def state_key(axes, state):
    return json.dumps(dict(axes=[axis_record(a) for a in axes], state=state),
                      ensure_ascii=False, sort_keys=True, allow_nan=False)


def save_project(path, doc, axes, warnings, state):
    if doc is None or not axes:
        raise ValueError('Abra un dibujo antes de guardar el proyecto.')
    validate_state(state, axes)
    stream = io.StringIO()
    doc.write(stream)
    payload = dict(format=FORMAT, schema_version=SCHEMA_VERSION, app_version='0.9.8',
                   cad_dxf=stream.getvalue(), axes=[axis_record(a) for a in axes],
                   warnings=list(warnings), state=state)
    # Comprobar la representación completa antes de escribir en disco.
    encoded = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
    path = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='.' + path.name + '.', suffix='.tmp', delete=False) as out:
            temporary = Path(out.name)
            out.write(encoded)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return path


def open_project(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
        if not isinstance(data, dict) or data.get('format') not in (FORMAT, 'ReplanteaProject'):
            raise ValueError('No es un proyecto Peka. Ejes.json es un informe de exportación, no un proyecto guardado.')
        if type(data.get('schema_version')) is not int or data['schema_version'] != SCHEMA_VERSION:
            raise ValueError('Versión de proyecto no admitida. Abra el archivo con una versión compatible de Peka.')
        doc = ezdxf.read(io.StringIO(data['cad_dxf']))
        axes = []
        handles, names = set(), set()
        source_handles = {entity.dxf.handle for entity in doc.modelspace()}
        for record in data['axes']:
            handle, name, layer = record['handle'], record['name'], record['layer']
            if not all(isinstance(v, str) and v.strip() for v in (handle, name, layer)):
                raise ValueError('Eje sin identificador, nombre o capa.')
            if handle in handles or name in names or handle not in source_handles:
                raise ValueError('Ejes duplicados o sin geometría CAD de origen.')
            segments = [Segment(point(s['a']), point(s['b']), number(s['bulge'])) for s in record['segments']]
            if not segments or not all(math.isfinite(s.length) and (s.radius is None or math.isfinite(s.radius)) for s in segments):
                raise ValueError('Eje sin geometría válida.')
            axes.append(Axis(handle, name, layer, segments, flag(record, 'closed'),
                             flag(record, 'selected'), number(record['pk0']), flag(record, 'roundabout')))
            handles.add(handle)
            names.add(name)
        if not axes:
            raise ValueError('El proyecto no contiene ejes.')
        state = data['state']
        validate_state(state, axes)
        warnings = data['warnings']
        if not isinstance(warnings, list) or not all(isinstance(w, str) for w in warnings):
            raise ValueError('Lista de incidencias no válida.')
        if data.get('app_version') in ('0.9.0','0.9.1') and state['label_overrides']:
            state['label_overrides']={}
            warnings.append('Numeración de curvas actualizada: se han retirado las posiciones manuales antiguas de etiquetas para evitar asociarlas a puntos distintos. Orden y configuración de ejes conservados.')
        if data.get('app_version') in ('0.9.2','0.9.3','0.9.4','0.9.5','0.9.6') and any(a.roundabout for a in axes) and state['label_overrides']:
            state['label_overrides']={}
            warnings.append('Centros de glorietas unificados: posiciones manuales antiguas de etiquetas retiradas para evitar referencias incorrectas. Orden y configuración de ejes conservados.')
        return doc, axes, warnings, state
    except (KeyError, TypeError, json.JSONDecodeError, OverflowError) as error:
        raise ValueError('El proyecto está incompleto o contiene datos no válidos.') from error


def geometry_key(axis):
    """Geometría equivalente en ambos sentidos, independiente del handle/nombre."""
    def key(segments):
        items = tuple((*(round(v, 6) for v in s.a), *(round(v, 6) for v in s.b), round(s.bulge, 12)) for s in segments)
        if axis.closed and items:
            return min(items[i:] + items[:i] for i in range(len(items)))
        return items
    reverse = [Segment(s.b, s.a, -s.bulge) for s in axis.segments[::-1]]
    return axis.closed, min(key(axis.segments), key(reverse))


def import_candidates(existing, incoming):
    seen = {geometry_key(a) for a in existing}
    candidates = []
    for axis in incoming:
        key = geometry_key(axis)
        duplicate = key in seen
        candidates.append((axis, duplicate))
        seen.add(key)
    return candidates


def append_axes(doc, axes, incoming_doc, incoming_axes, handles):
    """Transacción en copia: solo importa las entidades elegidas, sin tocar las existentes."""
    if doc.units and incoming_doc.units and doc.units != incoming_doc.units:
        raise ValueError('Los dibujos declaran unidades diferentes. Unifique las unidades en CAD antes de añadir ejes; no se aplica escala automática.')
    chosen = set(handles)
    if not chosen.issubset({a.handle for a in incoming_axes}):
        raise ValueError('La selección contiene ejes que no pertenecen al dibujo nuevo.')
    target = copy.deepcopy(doc)
    combined = copy.deepcopy(axes)
    modelspace = target.modelspace()
    importer = Importer(incoming_doc, target)
    seen = {geometry_key(a) for a in axes}
    names = {a.name for a in axes}
    added, skipped = [], 0
    for axis in incoming_axes:
        if axis.handle not in chosen:
            continue
        key = geometry_key(axis)
        if key in seen:
            skipped += 1
            continue
        entity = incoming_doc.entitydb.get(axis.handle)
        if entity is None or entity.dxftype() not in ('LINE', 'ARC', 'CIRCLE', 'LWPOLYLINE'):
            raise ValueError('No se encuentra una entidad CAD compatible para el eje seleccionado.')
        # Estas entidades importan una sola entidad principal en modelspace.
        before = len(modelspace)
        importer.import_entity(entity)
        if len(modelspace) != before + 1:
            raise ValueError('No se ha podido importar íntegramente el eje.')
        new_entity = list(modelspace)[-1]
        new_axis = copy.deepcopy(axis)
        new_axis.handle = new_entity.dxf.handle
        if new_axis.name in names:
            n = len(combined) + 1
            while f'E{n:02d}' in names:
                n += 1
            new_axis.name = f'E{n:02d}'
        combined.append(new_axis)
        added.append(new_axis.handle)
        names.add(new_axis.name)
        seen.add(key)
    importer.finalize()
    return target, combined, added, skipped


def remap_offsets(old_result, new_result, overrides):
    """Mantiene etiquetas movidas aunque cambie la agrupación de puntos compartidos."""
    if old_result is None or new_result is None:
        return {}
    moved = [(loc['p'], overrides['='.join(loc['labels'])]) for loc in old_result.locations
             if '='.join(loc['labels']) in overrides]
    return {'='.join(loc['labels']): position for loc in new_result.locations
            for p, position in moved if dist(p, loc['p']) < EPS}
