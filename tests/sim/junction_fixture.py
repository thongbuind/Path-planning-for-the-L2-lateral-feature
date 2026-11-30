"""Dựng cặp xodr/xosc giao lộ cho test: ego đi thẳng S -> N, kèm các xe và người đi bộ tùy chọn."""

import json
from pathlib import Path
import xml.etree.ElementTree as ET

from sim.world import junction_gen as gen

TEMPLATE = """<?xml version='1.0' encoding='utf-8'?>
<OpenSCENARIO>
  <FileHeader author="Path Planner" date="2026-11-30T00:00:00Z" description="fixture" revMajor="1" revMinor="3" />
  <ParameterDeclarations>
    <ParameterDeclaration name="scenario_id" parameterType="string" value="T" />
    <ParameterDeclaration name="variant" parameterType="string" value="a" />
    <ParameterDeclaration name="description" parameterType="string" value="fixture" />
  </ParameterDeclarations>
  <CatalogLocations />
  <RoadNetwork>
    <LogicFile filepath="j.xodr" />
{signals}
  </RoadNetwork>
  <Entities>
{entities}
  </Entities>
  <Storyboard>
    <Init>
      <Actions>
{commands}
{privates}
      </Actions>
    </Init>
    <StopTrigger>
      <ConditionGroup>
        <Condition name="end" delay="0" conditionEdge="none">
          <ByValueCondition>
            <SimulationTimeCondition value="{duration}" rule="greaterOrEqual" />
          </ByValueCondition>
        </Condition>
      </ConditionGroup>
    </StopTrigger>
  </Storyboard>
</OpenSCENARIO>
"""

VEHICLE = """    <ScenarioObject name="{name}">
      <Vehicle name="{name}" vehicleCategory="{category}">
        <BoundingBox><Center x="0" y="0" z="0.75" /><Dimensions width="{width}" length="{length}" height="1.5" /></BoundingBox>
        <Performance maxSpeed="60" maxAcceleration="10" maxDeceleration="10" />
        <Axles>
          <FrontAxle maxSteering="0.61" wheelDiameter="0.65" trackWidth="1.6" positionX="1.45" positionZ="0.325" />
          <RearAxle maxSteering="0" wheelDiameter="0.65" trackWidth="1.6" positionX="-1.45" positionZ="0.325" />
        </Axles>
{props}
      </Vehicle>
    </ScenarioObject>"""

EGO_PROPS = """<Properties>
          <Property name="pp:adapter" value="single-ego-v1" />
          <Property name="pp:profile" value="VP-0" />
          <Property name="pp:acc" value="off" />
          <Property name="pp:hwa_request_s" value="0" />
          <Property name="pp:hold_until_hwa" value="false" />
        </Properties>"""

PEDESTRIAN = """    <ScenarioObject name="{name}">
      <Pedestrian name="{name}" model="adult" mass="75" pedestrianCategory="pedestrian">
        <BoundingBox><Center x="0" y="0" z="0.9" /><Dimensions width="0.6" length="0.6" height="1.8" /></BoundingBox>
        <Properties />
      </Pedestrian>
    </ScenarioObject>"""


def _private(name, position, speed, route=None, trajectory=None):
    out = [f'<Private entityRef="{name}">',
           f'<PrivateAction><TeleportAction><Position>{position}</Position></TeleportAction></PrivateAction>']
    if speed is not None:
        out.append('<PrivateAction><LongitudinalAction><SpeedAction>'
                   '<SpeedActionDynamics dynamicsShape="step" dynamicsDimension="time" value="0" />'
                   f'<SpeedActionTarget><AbsoluteTargetSpeed value="{speed}" /></SpeedActionTarget>'
                   '</SpeedAction></LongitudinalAction></PrivateAction>')
    if route:
        points = "".join(f'<Waypoint routeStrategy="shortest"><Position><RoadPosition roadId="{r}" s="0" t="0" /></Position></Waypoint>'
                         for r in route)
        out.append(f'<PrivateAction><RoutingAction><AssignRouteAction><Route name="r" closed="false">{points}'
                   '</Route></AssignRouteAction></RoutingAction></PrivateAction>')
    if trajectory:
        verts = "".join(f'<Vertex time="{t}"><Position><WorldPosition x="{x}" y="{y}" h="0" /></Position></Vertex>'
                        for t, x, y in trajectory)
        out.append('<PrivateAction><RoutingAction><FollowTrajectoryAction><Trajectory name="t" closed="false">'
                   f'<Shape><Polyline>{verts}</Polyline></Shape></Trajectory>'
                   '<TimeReference><None /></TimeReference>'
                   '<TrajectoryFollowingMode followingMode="position" /></FollowTrajectoryAction></RoutingAction></PrivateAction>')
    out.append('</Private>')
    return "\n".join(out)


def write(directory, spec=None, *, ego_speed=13.9, duration=16.0, actors=(), camera=None, signals=None,
          start_s=60.0):
    """actors: ("lead", dict) trên làn ego không có lộ trình; ("route", dict(name, roads, s, t, speed));
    ("walker", dict(name, trajectory)). camera: dict cho pp:junction_camera:v1."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    spec = spec or gen.JunctionSpec()
    root = gen.generate(spec)
    ET.indent(root)
    ET.ElementTree(root).write(directory / "j.xodr", encoding="utf-8", xml_declaration=True)
    route, s0, t0 = gen.ego_route(spec)
    waypoints = "".join(
        f'<Waypoint routeStrategy="shortest"><Position><RoadPosition roadId="{r}" s="0" t="0" /></Position></Waypoint>'
        for r in route)
    entities = [VEHICLE.format(name="Ego", category="car", width=1.9, length=4.9, props=EGO_PROPS)]
    privates = [_private("Ego", f'<RoadPosition roadId="{route[0]}" s="{start_s}" t="{t0}"><Orientation type="relative" h="0" /></RoadPosition>',
                         ego_speed, route=route)]
    commands = []
    if camera is not None:
        commands.append(f'<UserDefinedAction><CustomCommandAction type="pp:junction_camera:v1">{json.dumps(camera)}</CustomCommandAction></UserDefinedAction>')
    for kind, a in actors:
        name = a["name"]
        if kind == "walker":
            entities.append(PEDESTRIAN.format(name=name))
            x, y = a["trajectory"][0][1:]
            privates.append(_private(name, f'<WorldPosition x="{x}" y="{y}" h="0" />', None, trajectory=a["trajectory"]))
            continue
        entities.append(VEHICLE.format(name=name, category=a.get("category", "car"), width=a.get("width", 1.9),
                                       length=a.get("length", 4.8), props=""))
        if kind == "lead":
            privates.append(_private(name, f'<RoadPosition roadId="{route[0]}" s="{a["s"]}" t="{t0}"><Orientation type="relative" h="0" /></RoadPosition>', a["speed"]))
        else:
            privates.append(_private(name, f'<RoadPosition roadId="{a["roads"][0]}" s="{a.get("s", 0)}" t="{a["t"]}" />',
                                     a["speed"], route=a["roads"]))
        if "profile" in a:
            commands.append('<UserDefinedAction><CustomCommandAction type="pp:traffic_speed:v1">'
                            + json.dumps({"entity": name, "profile": a["profile"]}) + '</CustomCommandAction></UserDefinedAction>')
    sig = ""
    if signals:
        phases = "".join(f'<Phase name="{n}" duration="{d}">' + "".join(
            f'<TrafficSignalState trafficSignalId="{k}" state="{v}" />' for k, v in st.items()) + '</Phase>'
            for n, d, st in signals)
        sig = f'<TrafficSignals><TrafficSignalController name="ctl1" delay="0">{phases}</TrafficSignalController></TrafficSignals>'
    text = TEMPLATE.format(signals=sig, entities="\n".join(entities), commands="\n".join(commands),
                           privates="\n".join(privates), duration=duration)
    path = directory / "T.xosc"
    path.write_text(text, encoding="utf-8")
    return path
