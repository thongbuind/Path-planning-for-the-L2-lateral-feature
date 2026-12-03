"""Đọc phần ASAM OpenSCENARIO 1.3.1 và OpenDRIVE 1.8.1 mà benchmark một xe ego sử dụng. Hành vi
riêng của SIL dùng pp:*.
"""

from copy import deepcopy
from dataclasses import replace
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np

from eval import departure
from interfaces import LineType, RoadEdgeType
from sim.faults.channel import ChannelFault
from sim.faults.ego_motion import EgoMotionFault
from sim.faults.lane import LaneFault
from sim.faults.sensor import SensorFault
from sim.runtime.clock import ClockFault
from sim.scenario import Scenario
from sim.vehicle.profiles import PROFILES
from sim.world.road import (
    Lane, LaneGeometry, LanePaint, LaneSection, Marking, RoadEdgeSpec, RoadLayout, Segment,
    WidthPolynomial, lane_boundaries,
)
from sim.world.network import Network, NetworkError, build_route
from sim.world.signals import SignalPhase, SignalProgram
from sim.world.traffic import LateralMotion, TrafficSpec
from sim.sensors.junction_camera import JunctionCameraConfig

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / 'benchmark' / 'schema'
TOKEN = re.compile(r'\$([A-Za-z_][A-Za-z0-9_]*)')
CAMERA_VIEW_MAX_M = 126.0
PROTOCOLS = ('', 'Euro NCAP LSS', 'EU 2021/646', 'Euro NCAP LDC')


def number(value):
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f'non-finite number: {value}')
    return v


def text(value):
    if isinstance(value, bool):
        return str(value).lower()
    return repr(value) if isinstance(value, float) else str(value)


def node(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k: text(v) for k, v in attrs.items()})


def document(description):
    root = ET.Element('OpenSCENARIO')
    node(root, 'FileHeader', author='Path Planner', date='2026-11-11T00:00:00Z',
         description=description, revMajor=1, revMinor=3)
    return root


def write(root, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, space='  ')
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def parse(path):
    data = Path(path).read_bytes()
    if b'<!DOCTYPE' in data or b'<!ENTITY' in data:
        raise ValueError('DTD and entity declarations are not supported')
    return ET.fromstring(data)


def declarations(root):
    result = {}
    for p in root.findall('./ParameterDeclarations/ParameterDeclaration'):
        name, value = p.attrib['name'], p.attrib['value']
        if name in result:
            raise ValueError(f'duplicate parameter {name}')
        if p.attrib['parameterType'] == 'double':
            value = number(value)
        elif p.attrib['parameterType'] == 'boolean':
            if value not in ('true', 'false'):
                raise ValueError(f'invalid boolean {value}')
            value = value == 'true'
        elif p.attrib['parameterType'] != 'string':
            raise ValueError(f'unsupported parameter type: {p.attrib}')
        result[name] = value
    return result


def resolve(root, overrides=None):
    root = deepcopy(root)
    params = declarations(root)
    unknown = set(overrides or {}) - params.keys()
    if unknown:
        raise ValueError(f'undeclared parameters: {sorted(unknown)}')
    params.update(overrides or {})
    for p in root.findall('./ParameterDeclarations/ParameterDeclaration'):
        p.set('value', text(params[p.attrib['name']]))
    params = declarations(root)
    def sub(value):
        return TOKEN.sub(lambda m: text(params[m[1]]), value)
    for element in root.iter():
        for key, value in list(element.attrib.items()):
            element.set(key, sub(value))
        if element.text and '$' in element.text:
            element.text = sub(element.text)
    return root, params


def parameter_sets(path, suffix):
    """Mỗi bộ gán ghép có tên ổn định để ID không lệ thuộc thứ tự khai báo."""
    root = parse(Path(path).with_suffix(suffix))
    reference = root.find('./ParameterValueDistribution/ScenarioFile')
    if reference is None or reference.get('filepath') != Path(path).name:
        raise ValueError('parameter distribution references the wrong scenario')
    result = {}
    for values in root.findall('.//ParameterValueSet'):
        params = {p.attrib['parameterRef']: p.attrib['value'] for p in values}
        key = params['variant']
        if key in result:
            raise ValueError(f'duplicate parameter set {key}')
        result[key] = params
    return result


def anchors(path):
    return parameter_sets(path, '.anchors.xosc')


@lru_cache(maxsize=4096)
def geometry_end(x, y, heading, length, k0, k1):
    """Tính hướng giải tích và tích phân Gauss–Legendre cho vị trí clothoid."""
    z, weights = np.polynomial.legendre.leggauss(32)
    u = (z + 1) * length / 2
    angle = heading + k0 * u + (k1 - k0) * u * u / (2 * length)
    return (x + length / 2 * float(weights @ np.cos(angle)),
            y + length / 2 * float(weights @ np.sin(angle)),
            heading + (k0 + k1) * length / 2)


def road_xml(segments, lane_width):
    root = ET.Element('OpenDRIVE')
    node(root, 'header', revMajor=1, revMinor=8, name='ego lane reference', version='1.0')
    road = node(root, 'road', name='three lanes', length=sum(s.length for s in segments),
                id='1', junction='-1', rule='RHT')
    plan = node(road, 'planView')
    x = y = heading = distance = previous = 0.0
    for seg in segments:
        g = node(plan, 'geometry', s=distance, x=x, y=y, hdg=heading, length=seg.length)
        k0 = previous if seg.kind == 'clothoid' else seg.curvature_end
        k1 = seg.curvature_end
        if seg.kind == 'straight':
            node(g, 'line')
            k0 = k1 = 0.0
        elif seg.kind == 'arc':
            if abs(k1) < 1e-15:
                node(g, 'line')
            else:
                node(g, 'arc', curvature=k1)
        else:
            node(g, 'spiral', curvStart=k0, curvEnd=k1)
        x, y, heading = geometry_end(x, y, heading, seg.length, k0, k1)
        distance += seg.length
        previous = k1
    lanes = node(road, 'lanes')
    # Tâm làn -2 là đường tham chiếu để giữ khung Frenet của simulator.
    node(lanes, 'laneOffset', s=0, a=1.5 * lane_width, b=0, c=0, d=0)
    section = node(lanes, 'laneSection', s=0)
    centre = node(node(section, 'center'), 'lane', id=0, type='none', level=False)
    node(centre, 'roadMark', sOffset=0, type='solid', weight='standard', color='white', width=.15)
    right = node(section, 'right')
    for i in (1, 2, 3):
        lane = node(right, 'lane', id=-i, type='driving', level=False)
        node(lane, 'width', sOffset=0, a=lane_width, b=0, c=0, d=0)
        node(lane, 'roadMark', sOffset=0, type='solid' if i == 3 else 'broken',
             weight='standard', color='white', width=.15)
    return root


def _road_signature(element):
    def value(v):
        try:
            return number(v)
        except ValueError:
            return v
    return (element.tag, sorted((key, value(v)) for key, v in element.attrib.items()),
            [_road_signature(child) for child in element])


def _road_cross_section(road):
    lanes = road.find('lanes')
    if lanes is None or len(lanes.findall('laneSection')) != 1 or len(lanes.findall('laneOffset')) != 1:
        raise ValueError('one lane section and offset required')
    section = lanes.find('laneSection')
    rights = section.findall('./right/lane')
    centre = section.findall('./center/lane')
    if (number(section.attrib['s']) != 0 or not 1 <= len(rights) <= 3
            or [lane.get('id') for lane in rights] != [str(-i - 1) for i in range(len(rights))]
            or len(centre) != 1 or centre[0].get('id') != '0' or centre[0].get('type') != 'none'):
        raise ValueError('expected one to three right driving lanes starting at zero')
    widths = []
    for lane in rights:
        if lane.get('type') != 'driving' or len(lane.findall('width')) != 1:
            raise ValueError('one constant width per driving lane required')
        w = lane.find('width')
        if any(number(w.attrib[k]) != 0 for k in ('sOffset', 'b', 'c', 'd')):
            raise ValueError('variable lane width unsupported')
        widths.append(number(w.attrib['a']))
    offset = lanes.find('laneOffset')
    if len(set(widths)) != 1 or widths[0] <= 0 or any(number(offset.attrib[k]) != 0 for k in ('s', 'b', 'c', 'd')):
        raise ValueError('unequal lane widths or variable lane offset unsupported')
    width = widths[0]
    lane_position = number(offset.attrib['a']) / width - 0.5
    ego = round(lane_position)
    if not 0 <= ego < len(rights) or not math.isclose(lane_position, ego, abs_tol=1e-9):
        raise ValueError('the ego lane must be centred on the reference line')
    return width, ego, centre + rights


_EDGE_MARKS = {'edge': RoadEdgeType.UNKNOWN, 'grass': RoadEdgeType.GRASS_GRAVEL,
               'curb': RoadEdgeType.CURB}
_DOUBLE_MARKS = {'solid solid', 'broken solid', 'solid broken', 'broken broken'}


def _barrier_geometry(obj, road_length):
    repeat = obj.findall('repeat')
    if (obj.get('type') != 'barrier' or obj.get('dynamic', 'no') != 'no'
            or any(number(obj.get(name, 0)) != 0 for name in ('s', 'hdg', 'pitch', 'roll'))
            or len(repeat) != 1 or repeat[0].get('detachFromReferenceLine', 'false') != 'false'):
        raise ValueError('only static barriers following the full road are supported')
    span = repeat[0]
    t, width = number(span.attrib['tStart']), number(span.get('widthStart', obj.get('width', 0)))
    if (number(span.attrib['s']) != 0 or number(span.attrib['distance']) != 0
            or not math.isclose(number(span.attrib['length']), road_length, abs_tol=1e-7)
            or number(span.attrib['tEnd']) != t or number(span.get('widthEnd', obj.get('width', 0))) != width
            or width <= 0 or abs(t) <= width / 2):
        raise ValueError('a barrier must have a constant offset and width along the full road')
    return t, width, span


def _layout_from_road(road, segments, width, ego, lanes):
    expected = road_xml(segments, width).find('road/lanes')
    if road.find('objects') is None and _road_signature(road.find('lanes')) == _road_signature(expected):
        return None

    markings = {}
    edges = [None, None]
    for index, lane in enumerate(lanes):
        marks = lane.findall('roadMark')
        if not marks:
            continue
        if len(marks) != 1 or number(marks[0].attrib['sOffset']) != 0:
            raise ValueError('only one constant marking per boundary is supported')
        mark = marks[0]
        kind = mark.attrib['type']
        offset = (ego + 0.5 - index) * width
        if kind == 'none':
            continue
        if kind in _EDGE_MARKS:
            if index not in (0, len(lanes) - 1):
                raise ValueError('physical road edge must delimit the road')
            edges[0 if offset > 0 else 1] = RoadEdgeSpec(offset, _EDGE_MARKS[kind])
            continue
        if kind not in {'solid', 'broken'} | _DOUBLE_MARKS:
            raise ValueError(f'unsupported road marking: {kind}')
        paint_width = number(mark.attrib['width'])
        if not 0 < paint_width < width:
            raise ValueError('invalid marking width')
        near_side = kind.split()[-1 if index <= ego else 0]
        line_type = LineType.DOUBLE if kind in _DOUBLE_MARKS else (
            LineType.DASHED if kind == 'broken' else LineType.SOLID)
        markings[index] = Marking(offset - math.copysign(paint_width / 2, offset), line_type,
                                  near_side == 'broken')
    for obj in road.findall('./objects/object'):
        t, thickness, _ = _barrier_geometry(obj, number(road.attrib['length']))
        side = 0 if t > 0 else 1
        face = t - math.copysign(thickness / 2, t)
        if edges[side] is None or abs(face) <= abs(edges[side].offset_m):
            edges[side] = RoadEdgeSpec(face, RoadEdgeType.BARRIER)
    return RoadLayout(tuple(markings.get(index) for index in range(ego - 1, ego + 3)), tuple(edges))


def _legacy_layout(road):
    sections = road.findall('./lanes/laneSection')
    if len(sections) != 1 or sections[0].find('left') is not None:
        return False
    lanes = sections[0].findall('./right/lane')
    widths = [lane.findall('width') for lane in lanes]
    return (bool(lanes) and all(lane.get('type') == 'driving' for lane in lanes)
            and all(len(w) == 1 and all(number(w[0].attrib[k]) == 0
                                        for k in ('sOffset', 'b', 'c', 'd')) for w in widths)
            and len({number(w[0].attrib['a']) for w in widths}) == 1)


def _lane_paint(lane):
    marks = lane.findall('roadMark')
    if not marks:
        return None
    if len(marks) != 1 or number(marks[0].attrib['sOffset']) != 0:
        raise ValueError('one marking starting at the lane section is supported')
    kind = marks[0].attrib['type']
    if kind == 'none':
        return None
    if kind not in {'solid', 'broken'} | _DOUBLE_MARKS:
        raise ValueError(f'unsupported marking on a variable-width road: {kind}')
    width = number(marks[0].attrib['width'])
    if width <= 0:
        raise ValueError('marking width must be positive')
    paint_type = (LineType.DOUBLE if kind in _DOUBLE_MARKS else
                  LineType.DASHED if kind == 'broken' else LineType.SOLID)
    return LanePaint(width, paint_type, kind.split()[-1] == 'broken', kind.split()[0] == 'broken')


def _width_polynomials(lane, length):
    widths = tuple(WidthPolynomial(*(number(w.attrib[k]) for k in ('sOffset', 'a', 'b', 'c', 'd')))
                   for w in lane.findall('width'))
    starts = [width.start_m for width in widths]
    if not starts or starts[0] != 0 or any(a >= b for a, b in zip(starts, starts[1:] + [length])):
        raise ValueError('width records must start at zero and increase within the lane section')
    for i, (width, stop) in enumerate(zip(widths, starts[1:] + [length])):
        length_m = stop - width.start_m
        extrema = np.roots([3 * width.d, 2 * width.c, width.b])
        samples = [0.0, length_m, *(float(r.real) for r in extrema
                                   if np.isreal(r) and 0 < r.real < length_m)]
        values = [width.at(width.start_m + ds) for ds in samples]
        if min(values) < -1e-9:
            raise ValueError('lane width becomes negative')
        if i + 1 < len(widths) and not math.isclose(values[1], widths[i + 1].a, abs_tol=1e-7):
            raise ValueError('discontinuous width records')
    return widths


def _variable_layout(road):
    length = number(road.attrib['length'])
    offsets = road.findall('./lanes/laneOffset')
    if (len(offsets) != 1 or any(number(offsets[0].attrib[k]) != 0 for k in ('s', 'b', 'c', 'd'))
            or road.find('objects') is not None):
        raise ValueError('variable-width roads need one constant laneOffset and no road objects')
    offset = number(offsets[0].attrib['a'])
    source = road.findall('./lanes/laneSection')
    starts = [number(section.attrib['s']) for section in source]
    if not starts or starts[0] != 0 or any(a >= b for a, b in zip(starts, starts[1:] + [length])):
        raise ValueError('lane sections must start at zero and increase within the road')
    sections = []
    driving = {'driving', 'entry', 'exit', 'onRamp', 'offRamp'}
    for section, start, stop in zip(source, starts, starts[1:] + [length]):
        centers = section.findall('./center/lane')
        if len(centers) != 1 or centers[0].get('id') != '0' or centers[0].get('type') != 'none':
            raise ValueError('lane section needs a single center lane with id 0')
        bands = []
        for side, sign in (('left', 1), ('right', -1)):
            lanes = sorted(section.findall(f'./{side}/lane'), key=lambda lane: abs(int(lane.attrib['id'])))
            for i, lane in enumerate(lanes, 1):
                lane_id = int(lane.attrib['id'])
                kind = lane.attrib['type']
                if lane_id != sign * i or kind not in driving | {'stop', 'shoulder', 'restricted'}:
                    raise ValueError('expected consecutive supported lane IDs on each side')
                if any(int(link.attrib['id']) != lane_id for link in lane.findall('./link/*')):
                    raise ValueError('variable-width lane links must keep their lane ID')
                direction = lane.get('direction', 'standard')
                standard_forward = (sign < 0) == (road.get('rule', 'RHT') == 'RHT')
                forward = ((direction == 'standard' and standard_forward)
                           or (direction == 'reversed' and not standard_forward))
                bands.append(Lane(lane_id, _width_polynomials(lane, stop - start),
                                  _lane_paint(lane), kind in driving, forward))
        if not 1 <= len(bands) <= 4:
            raise ValueError('expected one to four lanes per section')
        sections.append(LaneSection(start, offset, tuple(bands), _lane_paint(centers[0])))
    entry = sections[0]
    ego = []
    for lane in entry.lanes:
        low, high = entry.bounds(lane.id, 0.0)
        if lane.driving and high > low and math.isclose(low + high, 0.0, abs_tol=1e-9):
            ego.append((lane.id, high - low))
    if len(ego) != 1:
        raise ValueError('the ego lane must be centred on the reference line at entry')
    ego_id, width = ego[0]
    if any(lane.id == ego_id and not lane.driving for section in sections for lane in section.lanes):
        raise ValueError('the reference lane must be a driving lane wherever it exists')
    for before, after in zip(sections, sections[1:]):
        at = after.start_m
        # Làn chỉ xuất hiện hoặc biến mất ở bề rộng bằng 0 để mép chung liên tục.
        boundaries = {lane.id for lane in before.lanes + after.lanes}
        if any(not math.isclose(before.boundary_at(i, at), after.boundary_at(i, at), abs_tol=1e-7)
               for i in boundaries):
            raise ValueError('discontinuous lane boundary at a section change')
    geometry = LaneGeometry(tuple(sections), ego_id)
    right, left = lane_boundaries(ego_id)
    markings = tuple(paint.marking(entry.boundary_at(boundary, 0.0), side) if paint else None
                     for boundary, side in ((left + 1, 1), (left, 1), (right, -1), (right - 1, -1))
                     for paint in (entry.paint(boundary),))
    return width, RoadLayout(markings, geometry=geometry)


def _set_road_width(road, new_width):
    if not _legacy_layout(road):
        width, _ = _variable_layout(road)
        if not math.isclose(new_width, width, rel_tol=0.0, abs_tol=1e-12):
            scale = new_width / width
            offset = road.find('./lanes/laneOffset')
            offset.set('a', text(number(offset.attrib['a']) * scale))
            for record in road.findall('./lanes/laneSection/*/lane/width'):
                for coefficient in ('a', 'b', 'c', 'd'):
                    record.set(coefficient, text(number(record.attrib[coefficient]) * scale))
        return
    width, ego, lanes = _road_cross_section(road)
    if new_width == width:
        return
    offset = road.find('./lanes/laneOffset')
    offset.set('a', text((ego + 0.5) * new_width))
    for lane in lanes[1:]:
        lane.find('width').set('a', text(new_width))
    for obj in road.findall('./objects/object'):
        t, thickness, span = _barrier_geometry(obj, number(road.attrib['length']))
        half = math.copysign(thickness / 2, t)
        scaled_t = (t - half) * new_width / width + half
        obj.set('t', text(scaled_t))
        span.set('tStart', text(scaled_t))
        span.set('tEnd', text(scaled_t))


def _read_road(root, width_override=None):
    allowed = {'OpenDRIVE', 'header', 'road', 'planView', 'geometry', 'line', 'arc',
               'spiral', 'lanes', 'laneOffset', 'laneSection', 'center', 'left', 'right',
               'link', 'predecessor', 'successor',
               'lane', 'width', 'roadMark', 'objects', 'object', 'repeat'}
    if root.tag != 'OpenDRIVE' or any(e.tag not in allowed for e in root.iter()) or len(root.findall('road')) != 1:
        raise ValueError('unsupported OpenDRIVE subset: one flat road required')
    road = root.find('road')
    if road is None or road.get('id') != '1' or road.get('junction') != '-1' or road.get('rule') != 'RHT':
        raise ValueError('expected non-junction road 1')
    segments = []
    x = y = heading = distance = previous = 0.0
    for g in road.findall('./planView/geometry'):
        if len(g) != 1:
            raise ValueError('one geometry primitive required')
        for key, expected in [('s', distance), ('x', x), ('y', y), ('hdg', heading)]:
            if not math.isclose(number(g.attrib[key]), expected, abs_tol=1e-7):
                raise ValueError(f'discontinuous road geometry: {key}')
        length = number(g.attrib['length'])
        shape = g[0]
        k1 = 0.0 if shape.tag == 'line' else number(shape.attrib['curvature' if shape.tag == 'arc' else 'curvEnd'])
        k0 = previous if shape.tag == 'spiral' else k1
        if shape.tag == 'spiral' and not math.isclose(number(shape.attrib['curvStart']), k0, abs_tol=1e-12):
            raise ValueError('discontinuous spiral curvature')
        segments.append(Segment({'line': 'straight', 'arc': 'arc', 'spiral': 'clothoid'}[shape.tag], length, k1))
        x, y, heading = geometry_end(x, y, heading, length, k0, k1)
        distance += length
        previous = k1
    if not segments or not math.isclose(number(road.attrib['length']), distance, abs_tol=1e-7):
        raise ValueError('road length mismatch')
    if width_override is not None:
        _set_road_width(road, width_override)
    if _legacy_layout(road):
        width, ego, lanes = _road_cross_section(road)
        layout = _layout_from_road(road, segments, width, ego, lanes)
    else:
        width, layout = _variable_layout(road)
    return tuple(segments), width, layout


def read_road(path):
    segments, width, _ = _read_road(parse(path))
    return segments, width


# Bảng ánh xạ lệnh lỗi sang trường Scenario và kiểu lỗi; duration -1 kéo dài tới hết run.
FAULT_COMMANDS = {
    'pp:channel_fault:v1': ('channel_faults', ChannelFault),
    'pp:sensor_fault:v1': ('sensor_faults', SensorFault),
    'pp:clock_fault:v1': ('clock_faults', ClockFault),
    'pp:ego_motion_fault:v1': ('ego_motion_faults', EgoMotionFault),
}


def request_events(spec):
    """Đọc các khung HWA, LKA, ELK theo enum ICD 5.6; tlc mặc định vô cực."""
    from interfaces import CancelReason, ElkReason, FunctionRequest, RequestState, Side
    from sim.stand_ins.scripted import RequestEvent
    events = []
    for event in spec.get('events', []):
        if set(event) - {'at_s', 'requests', 'driver_override', 'trigger'} or len(event['requests']) != 3:
            raise ValueError('a request event needs at_s and three requests')
        requests = tuple(FunctionRequest(RequestState[state], Side[side], math.inf, ElkReason[reason],
                                         CancelReason.NONE) for state, side, reason in event['requests'])
        events.append(RequestEvent(round(number(event['at_s']) * 1e6), requests,
                                   bool(event.get('driver_override', False)), event.get('trigger')))
    return tuple(events)


SIM_PROPERTIES_FIELDS = ('road_mu', 'eps_delay_s', 'perception_noise_scale', 'camera_latency_ms')
SIM_PROPERTIES = tuple('pp:' + f for f in SIM_PROPERTIES_FIELDS)


def enabled(command) -> bool:
    spec = json.loads(command.text or '{}')
    if 'enabled' not in spec:
        return True
    flag = spec.pop('enabled')
    if type(flag) is not bool:
        raise ValueError('"enabled" must be true or false')
    command.text = json.dumps(spec, ensure_ascii=False, separators=(',', ':'))
    return flag


def fault_of_command(command):
    kind = command.get('type')
    if kind == 'pp:lane_fault:v1':
        return 'lane_faults', fault_from_command(command)
    if kind not in FAULT_COMMANDS:
        raise ValueError(f'unsupported custom command {kind}')
    field_name, cls = FAULT_COMMANDS[kind]
    spec = json.loads(command.text or '{}')
    if 'trigger' in spec and cls is ClockFault:
        raise ValueError('clock faults hold for the whole run; they take no trigger')
    if spec.get('duration_s') == -1:
        spec['duration_s'] = None
    if 'indices' in spec:
        spec['indices'] = tuple(spec['indices'])
    for key in ('every', 'count'):
        if key in spec:
            if spec[key] != int(spec[key]):
                raise ValueError(f'{key} must be a whole number')
            spec[key] = int(spec[key])
    for key, value in spec.items():
        if isinstance(value, float):
            number(value)
    return field_name, cls(**spec)


def fault_from_command(command):
    if command.get('type') != 'pp:lane_fault:v1':
        raise ValueError(f'unsupported custom command {command.get("type")}')
    spec = json.loads(command.text or '{}')
    if 'value_between' in spec:
        # Lấy giá trị giữa hai tham số calibration. Lúc nạp kịch bản chưa biết planner đang chấm, nên dùng
        # PP_CALIBRATION nếu đặt, không thì bộ của Quintic (eval.calibration.file_for).
        from eval.calibration import for_version
        cal = for_version(None)
        low, high = (cal[name] for name in spec.pop('value_between'))
        spec['value'] = 0.5 * (low + high)
    if 'edges' in spec:
        spec['edges'] = tuple(spec['edges'])
    if spec.get('duration_s') == -1:
        spec['duration_s'] = None
    spec['lines'] = tuple(spec['lines'])
    fault = LaneFault(**spec)
    if (fault.start_s < 0 or (fault.duration_s is not None and fault.duration_s <= 0)
            or not (fault.lines or fault.edges) or any(i not in (0, 1, 2, 3) for i in fault.lines)
            or fault.sigma_c0 < 0 or fault.sigma_c1 < 0
            or (fault.kind == 'fade_line' and fault.value <= 0)
            or (fault.kind.startswith('view_') and not fault.value > 0)
            or any(i not in (0, 1) for i in fault.edges)):
        raise ValueError('invalid lane fault parameters')
    for v in (fault.start_s, fault.value, fault.sigma_c0, fault.sigma_c1, fault.period_s, fault.duty):
        number(v)
    if fault.duration_s is not None:
        number(fault.duration_s)
    return fault


TRAFFIC_KIND = {'car': 'CAR', 'van': 'CAR', 'truck': 'TRUCK', 'semitrailer': 'TRUCK', 'bus': 'TRUCK',
                'motorbike': 'MOTORCYCLE', 'bicycle': 'MOTORCYCLE'}


# Thẻ OpenSCENARIO thêm khi mạng đường có junction: lộ trình, quỹ đạo, người đi bộ, đèn tín hiệu.
JUNCTION_TAGS = {'Pedestrian', 'RoutingAction', 'AssignRouteAction', 'Route', 'Waypoint', 'FollowTrajectoryAction',
                 'Trajectory', 'Shape', 'Polyline', 'Vertex', 'WorldPosition', 'TrajectoryFollowingMode',
                 'TimeReference', 'Timing', 'None', 'TrafficSignals', 'TrafficSignalController', 'Phase',
                 'TrafficSignalState', 'SpeedAction', 'RoadPosition'}


def _signal_programs(root):
    programs = []
    for c in root.findall('./RoadNetwork/TrafficSignals/TrafficSignalController'):
        phases = tuple(SignalPhase(ph.get('name'), number(ph.get('duration')),
                                   tuple((st.get('trafficSignalId'), st.get('state'))
                                         for st in ph.findall('TrafficSignalState')))
                       for ph in c.findall('Phase'))
        programs.append(SignalProgram(c.get('name'), phases, number(c.get('delay', 0))))
    return tuple(programs)


def _junction_entities(path, root, params, objects, privates, network_root):
    """Ego, xe khác, người đi bộ và đèn trong mạng có junction. Trả về (RouteBuild, vị trí ego tổng hợp
    theo chuỗi, phần tử tốc độ ego, danh sách TrafficSpec, chương trình đèn)."""
    try:
        net = Network(network_root)

        def acts(name):
            return privates[name].findall('PrivateAction')

        def teleport(name):
            a = [x for x in acts(name) if x.find('TeleportAction') is not None]
            if len(a) != 1:
                raise ValueError(f'{name}: exactly one TeleportAction required')
            return a[0].find('TeleportAction/Position')

        def speed_of(name):
            a = [x for x in acts(name) if x.find('LongitudinalAction/SpeedAction') is not None]
            if not a:
                return None, None
            sp = a[0].find('LongitudinalAction/SpeedAction')
            tgt = sp.find('SpeedActionTarget/AbsoluteTargetSpeed')
            dyn = sp.find('SpeedActionDynamics')
            if tgt is None or dyn is None or dyn.get('dynamicsShape') != 'step' or number(dyn.get('value')) != 0:
                raise ValueError(f'{name}: only an instantaneous absolute initial speed is supported')
            return tgt, sp

        def route_roads(name):
            return [w.find('Position/RoadPosition').get('roadId') for w in
                    privates[name].findall('PrivateAction/RoutingAction/AssignRouteAction/Route/Waypoint')]

        def trajectory(name):
            verts = privates[name].findall(
                'PrivateAction/RoutingAction/FollowTrajectoryAction/Trajectory/Shape/Polyline/Vertex')
            return [(number(v.get('time')), number(v.find('Position/WorldPosition').get('x')),
                     number(v.find('Position/WorldPosition').get('y'))) for v in verts]

        pos = teleport('Ego').find('RoadPosition')
        roads = route_roads('Ego')
        if pos is None or len(roads) != 3 or pos.get('roadId') != roads[0]:
            raise ValueError('Ego needs a RoadPosition on the approach road and an AssignRouteAction '
                             'with three waypoints: approach, connecting road, exit')
        tgt, _ = speed_of('Ego')
        if tgt is None:
            raise ValueError('Ego needs an initial speed')
        s0, t0 = number(pos.get('s')), number(pos.get('t'))
        rb = build_route(net, roads, s0, t0)
        lane, sec = net.lane_at(roads[0], s0, t0)
        tc = float(net.lane_centre_t(roads[0], sec, lane, s0)[0])
        position = ET.Element('RoadPosition', {'roadId': '1', 's': text(s0), 't': text(t0 - tc)})
        orientation = pos.find('Orientation')
        position.append(orientation if orientation is not None else ET.Element('Orientation', type='relative', h='0'))
        traffic = []
        for i, obj in enumerate(objects[1:], start=1):
            name = obj.get('name')
            ped = obj.find('Pedestrian')
            el = ped if ped is not None else obj.find('Vehicle')
            dims = el.find('BoundingBox/Dimensions')
            given = {p.get('name'): p.get('value') for p in el.findall('Properties/Property')}
            if dims is None or set(given) - {'pp:present'} or given.get('pp:present', 'true') not in ('true', 'false'):
                raise ValueError('traffic actors need a bounding box; their only simulator property is pp:present')
            if given.get('pp:present') == 'false':
                continue
            kind = 'OTHER' if ped is not None else TRAFFIC_KIND.get(el.get('vehicleCategory'), 'OTHER')
            length, width = number(dims.get('length')), number(dims.get('width'))
            tgt_i, _ = speed_of(name)
            v0 = number(tgt_i.get('value')) if tgt_i is not None else 0.0
            tele = teleport(name)
            traj, waypoints = trajectory(name), route_roads(name)
            if traj:
                traffic.append(TrafficSpec(i, 0.0, 0.0, v0, length, width, 1, kind=kind,
                                           trajectory=tuple((t, *map(float, rb.to_sim((x, y)))) for t, x, y in traj)))
                continue
            rp = tele.find('RoadPosition')
            if waypoints:
                if rp is None or rp.get('roadId') != waypoints[0]:
                    raise ValueError(f'{name}: the route must start on the RoadPosition road')
                points = rb.lane_path(waypoints, number(rp.get('s')), number(rp.get('t')))
                traffic.append(TrafficSpec(i, 0.0, 0.0, v0, length, width, 1, kind=kind,
                                           route=tuple((float(x), float(y)) for x, y in points)))
                continue
            wp = tele.find('WorldPosition')
            if wp is not None:
                x, y = map(float, rb.to_sim((number(wp.get('x')), number(wp.get('y')))))
                traffic.append(TrafficSpec(i, 0.0, 0.0, 0.0, length, width, 1, kind=kind,
                                           trajectory=((0.0, x, y), (1.0, x, y))))
                continue
            if rp is None or rp.get('roadId') not in rb.route:
                raise ValueError(f'{name}: without a route an actor must be on an ego route road')
            k = rb.route.index(rp.get('roadId'))
            direction = 1
            o = rp.find('Orientation')
            if o is not None and abs(math.remainder(number(o.get('h', 0)), 2 * math.pi)) > 1e-9:
                direction = -1
            traffic.append(TrafficSpec(i, rb.stations[k] + number(rp.get('s')), number(rp.get('t')) - rb.centres[k],
                                       v0, length, width, direction, kind=kind))
        return rb, position, tgt, traffic, _signal_programs(root)
    except NetworkError as error:
        raise ValueError(f'invalid junction network: {error}') from error


def load_scenario(path, overrides=None):
    path = Path(path)
    root, params = resolve(parse(path), overrides)
    if root.tag != 'OpenSCENARIO' or root.find('Storyboard') is None:
        raise ValueError('expected OpenSCENARIO scenario document')
    supported = {'OpenSCENARIO', 'FileHeader', 'License', 'Properties', 'Property',
                 'ParameterDeclarations', 'ParameterDeclaration', 'CatalogLocations',
                 'RoadNetwork', 'LogicFile', 'Entities', 'ScenarioObject', 'Vehicle',
                 'BoundingBox', 'Center', 'Dimensions', 'Performance', 'Axles',
                 'FrontAxle', 'RearAxle', 'Storyboard', 'Init', 'Actions',
                 'UserDefinedAction', 'CustomCommandAction', 'Private', 'PrivateAction',
                 'TeleportAction', 'Position', 'RoadPosition', 'Orientation',
                 'LongitudinalAction', 'SpeedAction', 'SpeedActionDynamics',
                 'SpeedActionTarget', 'AbsoluteTargetSpeed', 'StopTrigger',
                 'ConditionGroup', 'Condition', 'ByValueCondition', 'SimulationTimeCondition'}
    road_file = root.find('./RoadNetwork/LogicFile')
    road_path = path.parent / road_file.attrib['filepath']
    # Đường không đọc được hoặc không có junction đi theo nhánh cũ, báo lỗi như trước.
    network_root = parse(road_path) if road_path.is_file() else None
    junction_mode = network_root is not None and Network.has_junction(network_root)
    if junction_mode:
        supported |= JUNCTION_TAGS
    unsupported = {e.tag for e in root.iter()} - supported
    if unsupported:
        raise ValueError(f'unsupported OpenSCENARIO elements: {sorted(unsupported)}')
    # Báo lỗi nếu có hành vi động mà simulator chưa hỗ trợ.
    if root.findall('.//Story') or root.findall('.//GlobalAction') or root.findall('.//CatalogReference'):
        raise ValueError('stories, global actions and catalog references are unsupported')
    objects = root.findall('./Entities/ScenarioObject')
    if not objects or objects[0].get('name') != 'Ego' or len({o.get('name') for o in objects}) != len(objects):
        raise ValueError('Ego must be the first entity; entity names must be unique')
    properties = {p.get('name'): p.get('value') for p in objects[0].findall('./Vehicle/Properties/Property')}
    required = {'pp:adapter', 'pp:profile', 'pp:acc', 'pp:hwa_request_s', 'pp:hold_until_hwa'}
    optional = {'pp:camera_view_m', 'pp:camera_view_start_m', 'pp:adas_mode', 'pp:lka_enabled', 'pp:elk_enabled',
                'pp:expect_intervention', 'pp:protocol', 'pp:hwa_view_gate', 'pp:expected_outcome',
                'pp:lane_merge_preview_m', 'pp:object_rear_view_m', 'pp:merge_expected',
                'pp:merge_complete_by_station_m',
                'pp:can_bus', 'pp:realism', 'pp:loop', 'pp:faults', 'pp:acc_set_mps'} | set(SIM_PROPERTIES)
    if not required <= set(properties) <= required | optional:
        raise ValueError('unsupported or missing simulator properties')
    if properties.get('pp:adapter') != 'single-ego-v1':
        raise ValueError('missing pp:adapter single-ego-v1')
    if properties['pp:profile'] not in PROFILES or properties['pp:acc'] not in ('off', 'on', 'ignore_limits'):
        raise ValueError('unknown profile or ACC mode')
    privates = {p.get('entityRef'): p for p in root.findall('./Storyboard/Init/Actions/Private')}
    if set(privates) != {o.get('name') for o in objects}:
        raise ValueError('every entity needs exactly one Private with its initial actions')
    def initial(name):
        actions = privates[name].findall('PrivateAction')
        if len(actions) != 2 or actions[0].find('TeleportAction') is None or actions[1].find('LongitudinalAction/SpeedAction') is None:
            raise ValueError('only initial teleport and absolute speed are supported')
        pos = actions[0].find('TeleportAction/Position/RoadPosition')
        spd = actions[1].find('LongitudinalAction/SpeedAction/SpeedActionTarget/AbsoluteTargetSpeed')
        dyn = actions[1].find('LongitudinalAction/SpeedAction/SpeedActionDynamics')
        if pos is None or spd is None or pos.get('roadId') != '1':
            raise ValueError('road position and absolute speed required')
        if dyn is None or dyn.get('dynamicsShape') != 'step' or dyn.get('dynamicsDimension') != 'time' or number(dyn.get('value')) != 0:
            raise ValueError('only instantaneous initial speed supported')
        return pos, spd
    network = None
    if junction_mode:
        network, position, speed, traffic, signals = _junction_entities(
            path, root, params, objects, privates, network_root)
    else:
        position, speed = initial('Ego')
        traffic = []
        for i, obj in enumerate(objects[1:], start=1):
            pos, spd = initial(obj.get('name'))
            dims = obj.find('./Vehicle/BoundingBox/Dimensions')
            given = {p.get('name'): p.get('value') for p in obj.findall('./Vehicle/Properties/Property')}
            if dims is None or set(given) - {'pp:present'} or given.get('pp:present', 'true') not in ('true', 'false'):
                raise ValueError('traffic vehicles need a bounding box; their only simulator property is pp:present')
            if given.get('pp:present') == 'false':
                continue
            heading = pos.find('Orientation')
            travel_direction = 1
            if heading is not None:
                angle = abs(math.remainder(number(heading.get('h', 0)), 2 * math.pi))
                if (heading.get('type') != 'relative' or any(number(heading.get(axis, 0)) != 0 for axis in ('p', 'r'))
                        or not (angle == 0 or math.isclose(angle, math.pi, abs_tol=1e-9))):
                    raise ValueError('traffic heading must be relative to the road, 0 or pi')
                travel_direction = 1 if angle == 0 else -1
            traffic.append(TrafficSpec(i, number(pos.get('s')), number(pos.get('t')), number(spd.get('value')),
                                       number(dims.get('length')), number(dims.get('width')), travel_direction,
                                       kind=TRAFFIC_KIND.get(obj.find('./Vehicle').get('vehicleCategory'), 'OTHER')))
    stop = root.find('./Storyboard/StopTrigger/ConditionGroup/Condition/ByValueCondition/SimulationTimeCondition')
    if stop is None:
        raise ValueError('time stop required')
    groups = root.findall('./Storyboard/StopTrigger/ConditionGroup')
    conditions = root.findall('./Storyboard/StopTrigger/ConditionGroup/Condition')
    if len(groups) != 1 or len(conditions) != 1 or conditions[0].get('conditionEdge') != 'none' or number(conditions[0].get('delay')) != 0:
        raise ValueError('only one immediate simulation time stop supported')
    if stop.get('rule') != 'greaterOrEqual':
        raise ValueError('only greaterOrEqual time stop supported')
    width_override = number(params['lane_width_m']) if 'lane_width_m' in params else None
    if junction_mode:
        if width_override is not None or number(params.get('curvature_scale', 1)) != 1 \
                or number(params.get('direction', 1)) != 1:
            raise ValueError('lane_width_m, curvature_scale and direction are not supported with a junction network')
        segments, width, layout = network.segments, network.lane_width, network.layout
    else:
        segments, width, layout = _read_road(parse(path.parent / road_file.attrib['filepath']), width_override)
        scale = number(params.get('curvature_scale', 1))
        direction = number(params.get('direction', 1))
        if scale <= 0 or direction not in (-1, 1):
            raise ValueError('positive curvature_scale and direction +/-1 required')
        segments = tuple(Segment(s.kind, s.length, s.curvature_end * scale * direction) for s in segments)
    junction_camera = None
    faults, departure_specs, extra_faults, request_specs = [], [], {}, []
    all_names = [o.get('name') for o in objects[1:]]
    names = [all_names[sp.id - 1] for sp in traffic]
    for command in root.findall('./Storyboard/Init/Actions/UserDefinedAction/CustomCommandAction'):
        if not enabled(command):
            continue
        if command.get('type') in ('pp:traffic_speed:v1', 'pp:traffic_lateral:v1'):
            entity = json.loads(command.text or '{}').get('entity')
            if entity in all_names and entity not in names:
                continue
        if command.get('type') == 'pp:junction_camera:v1':
            if not junction_mode or junction_camera is not None:
                raise ValueError('pp:junction_camera:v1 needs a junction network, once')
            spec = json.loads(command.text or '{}')
            for key, value in spec.items():
                if isinstance(value, float):
                    number(value)
            junction_camera = JunctionCameraConfig(**spec)
        elif command.get('type') == 'pp:departure:v1':
            departure_specs.append(json.loads(command.text or '{}'))
        elif command.get('type') == 'pp:traffic_speed:v1':
            spec = json.loads(command.text or '{}')
            if set(spec) != {'entity', 'profile'} or spec['entity'] not in names:
                raise ValueError('pp:traffic_speed:v1 needs a known entity and a profile')
            i = names.index(spec['entity'])
            profile = tuple((number(t), number(v)) for t, v in spec['profile'])
            traffic[i] = replace(traffic[i], speed_profile=profile)
        elif command.get('type') == 'pp:traffic_lateral:v1':
            spec = json.loads(command.text or '{}')
            if set(spec) != {'entity', 'start_s', 'duration_s', 'target_offset_m'} or spec['entity'] not in names:
                raise ValueError('pp:traffic_lateral:v1 needs entity, start_s, duration_s, target_offset_m')
            i = names.index(spec.pop('entity'))
            motion = LateralMotion(**{k: number(v) for k, v in spec.items()})
            if traffic[i].lateral_motion is None:
                traffic[i] = replace(traffic[i], lateral_motion=motion)
            else:
                traffic[i] = replace(traffic[i], next_motions=(*traffic[i].next_motions, motion))
        elif command.get('type') == 'pp:requests:v1':
            request_specs.append(json.loads(command.text or '{}'))
        else:
            field_name, fault = fault_of_command(command)
            extra_faults.setdefault(field_name, []).append(fault)
    if len(departure_specs) > 1:
        raise ValueError('only one departure setup is supported')
    orientation = position.find('Orientation')
    if orientation is None or orientation.get('type') != 'relative' or any(number(orientation.get(k, 0)) != 0 for k in ('p', 'r')):
        raise ValueError('relative road orientation required')
    def flag(key):
        value = properties.get('pp:' + key, 'false')
        if value not in ('true', 'false'):
            raise ValueError(f'invalid {key}')
        return value == 'true'

    hwa = properties['pp:hwa_request_s']
    expect = properties.get('pp:expect_intervention', '')
    protocol = properties.get('pp:protocol', '')
    if expect not in ('', 'LKA', 'ELK', 'late ELK', 'none') or protocol not in PROTOCOLS:
        raise ValueError('unknown intervention expectation or protocol')
    outcome = properties.get('pp:expected_outcome', '')
    if outcome not in ('', 'drive', 'drive_limited', 'refuse'):
        raise ValueError('unknown expected outcome (Software Qualification Test Specification 5.3)')
    notes = {'description': params.get('description', '')}
    merge_expected = properties.get('pp:merge_expected', '')
    if merge_expected not in ('', 'merge', 'stop', 'either'):
        raise ValueError('unknown lane merge expectation')
    if merge_expected:
        notes['merge_expected'] = merge_expected
    merge_deadline = number(properties.get('pp:merge_complete_by_station_m', 0.0))
    if merge_deadline < 0:
        raise ValueError('invalid lane merge completion station')
    if merge_deadline:
        notes['merge_complete_by_station_m'] = merge_deadline
    if outcome:
        notes['expected_outcome'] = outcome
    if properties.get('pp:faults'):
        notes['faults'] = properties['pp:faults'].split(',')
    if expect:
        notes['expect_intervention'] = expect
    if protocol:
        notes['protocol'] = protocol
    scenario = Scenario(
        name=params['scenario_id'] + params['variant'], segments=segments, lane_width=width,
        speed_mps=number(speed.attrib['value']), profile=properties['pp:profile'],
        duration_s=number(stop.attrib['value']), hwa_request_s=None if hwa == 'off' else number(hwa),
        start_s=number(position.attrib['s']), start_offset_m=number(position.attrib['t']),
        start_heading_rad=number(orientation.attrib['h']), hold_until_hwa=flag('hold_until_hwa'),
        acc=properties['pp:acc'], lane_faults=tuple(extra_faults.pop('lane_faults', [])),
        acc_set_mps=number(properties['pp:acc_set_mps']) if 'pp:acc_set_mps' in properties else None,
        **{name: tuple(items) for name, items in extra_faults.items()},
        can_bus=flag('can_bus'), realism=flag('realism'), loop=properties.get('pp:loop', 'closed') or 'closed',
        camera_view_m=number(properties.get('pp:camera_view_m', 80.0)),
        camera_view_start_m=number(properties.get('pp:camera_view_start_m', 0.0)),
        lane_merge_preview_m=number(properties.get('pp:lane_merge_preview_m', 0.0)),
        object_rear_view_m=number(properties.get('pp:object_rear_view_m', 80.0)),
        traffic=tuple(traffic),
        notes=notes, road_layout=layout, adas_mode=properties.get('pp:adas_mode', 'scripted'),
        lka_enabled=flag('lka_enabled'), elk_enabled=flag('elk_enabled'),
        hwa_view_gate=flag('hwa_view_gate'),
        junction=network.junction if network else None,
        junction_camera=(junction_camera or JunctionCameraConfig()) if network else None,
        signals=signals if network else (),
        **{field: number(properties['pp:' + field]) for field in SIM_PROPERTIES_FIELDS if 'pp:' + field in properties})
    if request_specs:
        if len(request_specs) > 1 or scenario.adas_mode != 'scripted':
            raise ValueError('one pp:requests:v1, in scripted ADAS mode')
        scenario = replace(scenario, request_events=request_events(request_specs[0]))
    if departure_specs:
        scenario = departure.configure(scenario, **departure_specs[0])
    from eval.sweep import check_sim
    check_sim(scenario)
    if scenario.acc_set_mps is not None and not 0 < scenario.acc_set_mps <= 130 / 3.6 + 1e-10:
        raise ValueError('ACC set speed outside benchmark ODD')
    if not 2.5 <= width <= 5.5 or not 0 <= scenario.speed_mps <= 130 / 3.6 + 1e-10:
        raise ValueError('lane width or speed outside benchmark ODD')
    if not (10.0 <= scenario.camera_view_m <= CAMERA_VIEW_MAX_M
            and 0.0 <= scenario.camera_view_start_m < scenario.camera_view_m):
        raise ValueError('camera view outside 0 <= start < end, 10 <= end <= 126 m')
    if (scenario.duration_s <= 0 or (scenario.hwa_request_s is None and scenario.hold_until_hwa)
            or (scenario.hwa_request_s is not None and not 0 <= scenario.hwa_request_s <= scenario.duration_s)):
        raise ValueError('invalid scenario time')
    if not 0 <= scenario.start_s < sum(s.length for s in segments):
        raise ValueError('start position outside road')
    if scenario.start_s + scenario.speed_mps * scenario.duration_s > sum(s.length for s in segments):
        raise ValueError('road too short for requested run')
    return scenario


def scenario_xml(params, fault=False):
    root = document(params.get('description', params['scenario_id']))
    declarations_node = node(root, 'ParameterDeclarations')
    for key, value in params.items():
        node(declarations_node, 'ParameterDeclaration', name=key,
             parameterType='boolean' if isinstance(value, bool) else 'double' if isinstance(value, (float, int)) else 'string', value=value)
    node(root, 'CatalogLocations')
    node(node(root, 'RoadNetwork'), 'LogicFile', filepath='$road_file')
    vehicle = node(node(node(root, 'Entities'), 'ScenarioObject', name='Ego'), 'Vehicle', name='Ego', vehicleCategory='car')
    box = node(vehicle, 'BoundingBox')
    node(box, 'Center', x=1.45, y=0, z=.75)
    node(box, 'Dimensions', width=1.9, length=4.9, height=1.5)
    node(vehicle, 'Performance', maxSpeed=60, maxAcceleration=10, maxDeceleration=10)
    axles = node(vehicle, 'Axles')
    node(axles, 'FrontAxle', maxSteering=.61, wheelDiameter=.65, trackWidth=1.6, positionX=2.9, positionZ=.325)
    node(axles, 'RearAxle', maxSteering=0, wheelDiameter=.65, trackWidth=1.6, positionX=0, positionZ=.325)
    properties = node(vehicle, 'Properties')
    node(properties, 'Property', name='pp:adapter', value='single-ego-v1')
    for key in ('profile', 'acc', 'hwa_request_s', 'hold_until_hwa', 'camera_view_m', 'camera_view_start_m',
                'adas_mode', 'lka_enabled', 'elk_enabled', 'expect_intervention', 'protocol', 'hwa_view_gate',
                'expected_outcome', 'can_bus', 'realism', 'loop', 'lane_merge_preview_m',
                'object_rear_view_m', 'merge_expected', 'merge_complete_by_station_m', *SIM_PROPERTIES_FIELDS):
        if key in params:
            node(properties, 'Property', name='pp:' + key, value='$' + key)
    story = node(root, 'Storyboard')
    actions = node(node(story, 'Init'), 'Actions')
    if fault:
        command = node(node(actions, 'UserDefinedAction'), 'CustomCommandAction', type='pp:lane_fault:v1')
        command.text = ('{"kind":"$fault_kind","start_s":$fault_start_s,"duration_s":$fault_duration_s,'
                        '"lines":$fault_lines,"value":$fault_value,"sigma_c0":$fault_sigma_c0,"sigma_c1":$fault_sigma_c1}')
    private = node(actions, 'Private', entityRef='Ego')
    pos = node(node(node(node(private, 'PrivateAction'), 'TeleportAction'), 'Position'),
               'RoadPosition', roadId='1', s='$start_s_m', t='$start_offset_m')
    node(pos, 'Orientation', type='relative', h='$start_heading_rad')
    speed = node(node(node(private, 'PrivateAction'), 'LongitudinalAction'), 'SpeedAction')
    node(speed, 'SpeedActionDynamics', dynamicsShape='step', dynamicsDimension='time', value=0)
    node(node(speed, 'SpeedActionTarget'), 'AbsoluteTargetSpeed', value='$speed_mps')
    condition = node(node(node(story, 'StopTrigger'), 'ConditionGroup'), 'Condition', name='end', delay=0, conditionEdge='none')
    node(node(condition, 'ByValueCondition'), 'SimulationTimeCondition', value='$duration_s', rule='greaterOrEqual')
    return root


def concrete(path, destination, overrides=None):
    """Ghi cặp xosc/xodr tự chứa với tham số đường và profile đã phân giải."""
    path, destination = Path(path), Path(destination)
    scenario = load_scenario(path, overrides)
    root, params = resolve(parse(path), overrides)
    road_path = destination.with_suffix('.xodr')
    output_road = road_xml(scenario.segments, scenario.lane_width)
    if scenario.junction is not None:
        source_path = path.parent / root.find('./RoadNetwork/LogicFile').attrib['filepath']
        road_path.parent.mkdir(parents=True, exist_ok=True)
        road_path.write_bytes(source_path.read_bytes())
        output_road = None
    elif scenario.road_layout is not None:
        source_path = path.parent / root.find('./RoadNetwork/LogicFile').attrib['filepath']
        source_road = parse(source_path).find('road')
        _set_road_width(source_road, number(params.get('lane_width_m', scenario.lane_width)))
        road = output_road.find('road')
        road.remove(road.find('lanes'))
        road.append(source_road.find('lanes'))
        objects = source_road.find('objects')
        if objects is not None:
            road.append(objects)
    if output_road is not None:
        write(output_road, road_path)
    root.find('./RoadNetwork/LogicFile').set('filepath', road_path.name)
    root.find('FileHeader').set('description', scenario.notes['description'])
    for p in root.findall('./ParameterDeclarations/ParameterDeclaration'):
        if p.get('name') == 'road_file':
            p.set('value', road_path.name)
        if p.get('name') in ('curvature_scale', 'direction'):
            p.set('value', '1')
    profile = PROFILES[scenario.profile]
    if scenario.driver is not None:
        positions = {p.attrib['entityRef']: p.find('./PrivateAction/TeleportAction/Position/RoadPosition')
                     for p in root.findall('./Storyboard/Init/Actions/Private')}
        positions['Ego'].set('t', text(scenario.start_offset_m))
        names = [e.attrib['name'] for e in root.findall('./Entities/ScenarioObject')[1:]]
        for obj in scenario.traffic:
            position = positions[names[obj.id - 1]]
            position.set('s', text(obj.s0))
            position.set('t', text(obj.d))
    vehicle = root.find('./Entities/ScenarioObject/Vehicle')
    vehicle.set('mass', text(profile.mass))
    vehicle.find('./BoundingBox/Dimensions').set('width', text(profile.width_with_mirrors))
    vehicle.find('./BoundingBox/Center').set('x', text(profile.wheelbase / 2))
    vehicle.find('./Axles/FrontAxle').set('positionX', text(profile.wheelbase))
    vehicle.find('./Axles/FrontAxle').set('maxSteering', text(profile.max_wheel_angle))
    write(root, destination)
    return destination


FAULT_FLAGS = ('pp:hwa_view_gate', 'pp:can_bus', 'pp:realism')


def set_open_loop(destination):
    """Đổi một ca cụ thể sang vòng hở (Software Qualification Test Specification 4.1)."""
    destination = Path(destination)
    root = parse(destination)
    properties = root.find('./Entities/ScenarioObject/Vehicle/Properties')
    found = next((p for p in properties.findall('Property') if p.get('name') == 'pp:loop'), None)
    (found if found is not None else node(properties, 'Property', name='pp:loop')).set('value', 'open')
    write(root, destination)


def inject(destination, faults, trigger=None, offset_s=0.0, sim=None):
    """Chép các lệnh lỗi đã phân giải vào ca host. Offset tiêm theo SQTS 6."""
    from eval import labels
    destination = Path(destination)
    root = parse(destination)
    actions = root.find('./Storyboard/Init/Actions')
    at = list(actions).index(actions.find('Private'))
    properties = root.find('./Entities/ScenarioObject/Vehicle/Properties')

    def prop(name):
        return next((p for p in properties.findall('Property') if p.get('name') == name), None)

    def set_prop(name, value):
        (prop(name) if prop(name) is not None else node(properties, 'Property', name=name)).set('value', text(value))

    names = [n for n in (prop('pp:faults').get('value').split(',') if prop('pp:faults') is not None else []) if n]
    for path, params, name in faults:
        froot, _ = resolve(parse(path), params)
        for command in froot.findall('./Storyboard/Init/Actions/UserDefinedAction/CustomCommandAction'):
            if not enabled(command):
                continue
            spec = json.loads(command.text or '{}')
            if trigger is not None and command.get('type') != 'pp:clock_fault:v1':
                spec['trigger'], spec['start_s'] = trigger, offset_s
            action = ET.Element('UserDefinedAction')
            ET.SubElement(action, 'CustomCommandAction', type=command.get('type')).text = json.dumps(
                spec, ensure_ascii=False, separators=(',', ':'))
            actions.insert(at, action)
            at += 1
        given = {p.get('name'): p.get('value') for p in froot.findall('./Entities/ScenarioObject/Vehicle/Properties/Property')}
        for flag in FAULT_FLAGS:
            if given.get(flag) == 'true':
                set_prop(flag, 'true')
        if given.get('pp:loop') == 'open':
            set_prop('pp:loop', 'open')
        if given.get('pp:expected_outcome'):
            host = prop('pp:expected_outcome')
            set_prop('pp:expected_outcome', labels.stricter(host.get('value') if host is not None else None,
                                                            given['pp:expected_outcome']))
        names.append(name)
    for field, value in (sim or {}).items():
        if field not in SIM_PROPERTIES_FIELDS:
            raise ValueError(f'unknown simulator property {field}')
        set_prop('pp:' + field, float(value))
    set_prop('pp:faults', ','.join(names))
    write(root, destination)
    return destination


@lru_cache(maxsize=2)
def _schema(kind):
    import xmlschema
    path = (SCHEMA / 'openscenario-1.3.1' / 'OpenSCENARIO.xsd' if kind == 'xosc'
            else SCHEMA / 'opendrive-1.8.1' / 'OpenDRIVE_Core.xsd')
    return xmlschema.XMLSchema11(path, allow='local')


def validate(path):
    path = Path(path)
    _schema(path.suffix.lstrip('.')).validate(path)
