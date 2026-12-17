"""Build the project AMR and storage modules as editable STEP and browser GLB.

Dimensions are in millimetres. CAD +Y is the robot's forward direction.
Install CadQuery 2.8 and run this script from any directory.
"""
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).resolve().parents[1] / "continuous-factory-web" / "warehouse"
OUT.mkdir(exist_ok=True)
BLUE = cq.Color(.08, .20, .31)
GOLD = cq.Color(.98, .60, .10)
STEEL = cq.Color(.57, .65, .72)
DARK = cq.Color(.045, .060, .075)
CYAN = cq.Color(.12, .76, .91)
RED = cq.Color(.80, .07, .055)
GREEN = cq.Color(.12, .82, .44)
WHITE = cq.Color(.86, .90, .94)
RUBBER = cq.Color(.12, .14, .17)
ALLOY = cq.Color(.74, .79, .84)

def box(x, y, z, at=(0, 0, 0), radius=0):
    obj = cq.Workplane().box(x, y, z)
    if radius:
        obj = obj.edges("|Z").fillet(min(radius, min(x, y) * .45))
    return obj.translate(at)

def ring(radius, hole, depth, at, plane="XY"):
    workplane = cq.Workplane(plane).circle(radius)
    if hole:
        workplane = workplane.circle(hole)
    return workplane.extrude(depth / 2, both=True).translate(at)

def add(group, name, solid, color):
    if not solid.val().isValid():
        raise ValueError(f"Invalid solid: {name}")
    group.add(solid, name=name, color=color)

def fasteners(group, prefix, points, color=STEEL):
    for i, at in enumerate(points):
        add(group, f"{prefix}_{i+1:02}", cq.Workplane().polygon(6, 13).extrude(4).translate(at), color)

def export(assembly, filename):
    assembly.export(str(OUT / f"{filename}.step"))
    assembly.export(str(OUT / f"{filename}.glb"), tolerance=.20, angularTolerance=.22)

def beam_between(group, name, a, b, width, thickness, color):
    from math import atan2, degrees, hypot
    dx, dy, dz = (b[i] - a[i] for i in range(3))
    center = tuple((a[i] + b[i]) / 2 for i in range(3))
    if abs(dx) > .001:
        raise ValueError("Braces lie in a YZ plane")
    solid = box(width, thickness, hypot(dy, dz)).rotate(
        (0, 0, 0), (1, 0, 0), -degrees(atan2(dy, dz))
    )
    add(group, name, solid.translate(center), color)


robot = cq.Assembly(name="Warehouse_AMR")
base = cq.Assembly(name="Chassis")
add(base, "Folded_undertray", box(544, 747, 30, (0,0,44), 52), DARK)
body = box(580, 800, 164, (0,0,127), 55)
body = body.cut(box(537, 730, 142, (0,0,137), 45))
for side in (-1,1):
    body = body.cut(ring(108,0,110,(side*278,0,98),"YZ"))
for x,y in [(-229,331),(229,-331)]:
    body = body.cut(box(114,128,91,(x,y,158),20))
add(base, "Wheel_arch_monocoque", body, BLUE)
add(base, "Shock_absorbing_belt", box(575,794,26,(0,0,64),54).cut(box(548,767,28,(0,0,64),45)), RUBBER)
add(base, "Gasket", box(561,778,8,(0,0,211),48), DARK)
add(base, "Formed_upper_cover", box(563,782,83,(0,0,257.5),48).cut(box(314,112,30,(0,-285,306),10)), WHITE)
add(base, "Upper_guard_rail", box(561,777,9,(0,0,224),48).cut(box(537,751,12,(0,0,224),42)), GOLD)
add(base, "Battery_access_door", box(306,105,8,(0,-285,294),8), BLUE)
for x in (-90,90):
    add(base, f"Flush_pull_{x:+}", box(52,23,7,(x,-298,299),4).cut(box(35,10,10,(x,-298,299),3)), ALLOY)
for x,y in [(-229,331),(229,-331)]:
    add(base, f"Scanner_pod_{x:+}", ring(39,0,61,(x,y,154)), DARK)
    add(base, f"Scanner_window_{x:+}", ring(40,34,27,(x,y,160)), CYAN)
    add(base, f"Scanner_cap_{x:+}", ring(40,0,6,(x,y,185)), STEEL)
for end in (-1,1):
    for side in (-1,1):
        add(base, f"Bumper_insert_{end:+}_{side:+}", box(155,11,37,(side*106,end*390,109),5), DARK)
        add(base, f"Indicator_housing_{end:+}_{side:+}", box(100,13,20,(side*121,end*389,194),5), DARK)
        add(base, f"Indicator_lens_{end:+}_{side:+}", box(88,5,9,(side*121,end*397,194),3), CYAN)
    add(base, f"Depth_sensor_housing_{end:+}", box(83,25,30,(0,end*389,169),6), DARK)
    for x in (-24,0,24):
        add(base, f"Depth_optic_{end:+}_{x:+}", ring(8,0,7,(x,end*403,169),"XZ"), CYAN)
for side in (-1,1):
    add(base, f"E_stop_guard_{side:+}", ring(30,21,7,(side*218,-210,303)), DARK)
    add(base, f"E_stop_cap_{side:+}", ring(18,0,14,(side*218,-210,310)), RED)
    panel = box(9,151,45,(side*288,-235,124),3)
    for i in range(8):
        panel = panel.cut(box(13,9,24,(side*288,-291+i*16,124),2))
    add(base, f"Perforated_vent_{side:+}", panel, ALLOY)
    add(base, f"Vent_backing_{side:+}", box(5,142,40,(side*285,-235,124),3), DARK)
add(base, "Charging_contact_recess", box(124,16,30,(0,-394,113),4), DARK)
for x in (-30,30):
    add(base, f"Charging_contact_{x:+}", box(26,5,20,(x,-404,113),3), GOLD)
fasteners(base, "Service_fastener", [(x,y,298) for x in (-240,240) for y in (-260,-68,194,288)])
robot.add(base)

for i, (x, y, r, thick) in enumerate([(-260,0,98,48),(260,0,98,48),(-171,273,48,31),(171,273,48,31),(-171,-273,48,31),(171,-273,48,31)]):
    wheel = cq.Assembly(name=f"Wheel_{i+1}", loc=cq.Location(cq.Vector(x,y,r)))
    add(wheel, "Tire", ring(r, r-17, thick, (0,0,0), "YZ"), DARK)
    add(wheel, "Hub", ring(r-17, 12, thick-6, (0,0,0), "YZ"), STEEL)
    add(wheel, "Hub_cap", ring(17, 0, thick+2, (0,0,0), "YZ"), BLUE)
    for j in range(12):
        angle = j * 360 / 12
        groove = box(thick+1, 4, 14, (0,0,r-5)).rotate((0,0,0),(1,0,0),angle)
        add(wheel, f"Tread_{j+1}", groove, RUBBER)
    if i < 2:
        for j in range(6):
            bolt = ring(4,0,6,((1 if x>0 else -1)*25,0,48),"YZ")
            add(wheel, f"Hub_bolt_{j+1}", bolt.rotate((0,0,0),(1,0,0),j*60), ALLOY)
    robot.add(wheel)

mast = cq.Assembly(name="Lift_mast")
for x in (-156,156):
    post = box(61, 103, 1380, (x,-116,990), 5).cut(box(35,77,1382,(x,-116,990)))
    add(mast, f"Extruded_upright_{x:+}", post, STEEL)
    add(mast, f"Guide_rail_{x:+}", box(19,18,1260,(x,-55,1000),2), DARK)
    for i in range(8):
        add(mast, f"Rail_screw_{x:+}_{i}", ring(5,0,7,(x,-44,439+i*153),"XZ"), STEEL)
add(mast, "Lower_mount", box(385,184,20,(0,-116,316),13), GOLD)
add(mast, "Upper_tie", box(377,141,32,(0,-115,1670),8), GOLD)
add(mast, "Lead_screw", ring(17,0,1260,(0,-106,1000)), STEEL)
add(mast, "Drive_motor", ring(41,0,66,(0,-106,381)), DARK)
add(mast, "Cable_chain_guide", box(22,36,1190,(205,-125,982),4), DARK)
for i in range(26):
    link = box(31,44,26,(205,-120,416+i*44),4).cut(box(23,34,28,(205,-120,416+i*44),3))
    add(mast, f"Energy_chain_link_{i:02}", link, DARK)
for side in (-1,1):
    shroud = box(70,102,721,(side*155,-135,810),6).cut(box(74,81,700,(side*155,-114,810),4))
    add(mast, f"Folded_mast_guard_{side:+}",shroud, BLUE)
    add(mast, f"Limit_sensor_{side:+}", box(27,25,45,(side*140,-50,1560),3), GOLD)
add(mast, "Drive_gearbox", box(128,99,70,(0,-125,370),9), BLUE)
add(mast, "Motor_coupling", ring(29,9,32,(0,-106,430)), ALLOY)
add(mast, "Tower_beacon_base", ring(27,0,13,(133,-119,1691)), DARK)
add(mast, "Tower_beacon_lens", ring(23,0,34,(133,-119,1714)), CYAN)
fasteners(mast, "Mast_mount_screw", [(x,y,326) for x in (-167,167) for y in (-181,-54)])
robot.add(mast)

lift = cq.Assembly(name="Lift_carriage")
add(lift, "Cross_slide", box(355,142,72,(0,-55,-4),10), BLUE)
for x in (-155,155):
    add(lift, f"Linear_bearing_{x:+}", box(50,65,105,(x,-75,-7),7), DARK)
for x in (-88,88):
    add(lift, f"Telescopic_guide_{x:+}", box(46,470,32,(x,118,18),4), STEEL)
ram = cq.Assembly(name="Extension")
for x in (-84,84):
    add(ram, f"Sliding_rail_{x:+}", box(22,420,27,(x,92,19),4), BLUE)
add(ram, "Gripper_crosshead", box(302,71,48,(0,238,22),8), GOLD)
add(ram, "Force_sensor", box(94,35,26,(0,278,29),4), STEEL)
add(ram, "Jaw_drive_motor", ring(21,0,45,(0,238,57)), DARK)
add(ram, "Alignment_camera", box(44,19,26,(0,270,54),4), BLUE)
add(ram, "Alignment_camera_lens", ring(8,0,8,(0,282,54),"XZ"), CYAN)
fasteners(ram, "Crosshead_bolts", [(x,y,45) for x in (-116,116) for y in (221,257)])
for side, x in (("Left",-123),("Right",123)):
    jaw = cq.Assembly(name=f"Jaw_{side}", loc=cq.Location(cq.Vector(x,260,0)))
    add(jaw, "Carrier", box(35,155,32,(0,42,31),6), STEEL)
    add(jaw, "Finger", box(22,27,87,(0,78,-3),3), BLUE)
    add(jaw, "Elastomer_pad", box(11,31,49,(-8 if x>0 else 8,78,-20),3), DARK)
    ram.add(jaw)
lift.add(ram)
robot.add(lift)
export(robot, "warehouse-amr")

rack = cq.Assembly(name="Finished_Tray_Rack")
for x in (-601,601):
    for y in (-512,512):
        upright = box(65,66,2050,(x,y,1025),4)
        upright = upright.cut(box(51,52,2052,(x,y+11,1025)))
        holes = cq.Workplane("XZ").pushPoints([(x,z) for z in range(230,1901,82)]).slot2D(22,10,90).extrude(11,both=True).translate((0,y-30,0))
        upright = upright.cut(holes)
        add(rack, f"Perforated_folded_upright_{x:+}_{y:+}", upright, BLUE)
        plate = box(105,112,8,(x,y,4),5)
        for dx in (-36,36):
            for dy in (-37,37):
                plate = plate.cut(ring(5,0,14,(x+dx,y+dy,4)))
        add(rack, f"Four_hole_footplate_{x:+}_{y:+}", plate, STEEL)
        fasteners(rack, f"Anchor_{x:+}_{y:+}", [(x+dx,y+dy,8) for dx in (-36,36) for dy in (-37,37)])
    for z in (229,807,1385,1963):
        add(rack, f"Side_tie_{x:+}_{z}", box(28,1012,28,(x,0,z),2), STEEL)
    for i in range(3):
        lo, hi = 229+i*578, 807+i*578
        beam_between(rack, f"Diagonal_{x:+}_{i}",(x,-478,lo),(x,478,hi),24,23,STEEL)
    guard = box(91,87,410,(x,-564,213),13).cut(box(68,72,412,(x,-550,213),9))
    add(rack, f"Aisle_guard_{x:+}", guard, GOLD)
    add(rack, f"Guard_base_{x:+}", box(127,128,8,(x,-569,4),8), GOLD)
    fasteners(rack, f"Guard_anchors_{x:+}", [(x-44,-609,8),(x+44,-609,8)])
add(rack, "Bay_identification_crossrail", box(1165,42,104,(0,-512,1940),3), BLUE)
for level in range(4):
    top = 530 + 320 * level
    for y in (-482,482):
        beam = box(1165,48,52,(0,y,top-37),3).cut(box(1168,37,41,(0,y,top-37),2))
        add(rack, f"Box_beam_{level+1}_{y:+}", beam, GOLD)
        for x in (-582,582):
            endplate = box(6,66,116,(x,y,top-40),2)
            for z in (top-64,top-39,top-14):
                endplate = endplate.cut(ring(4,0,12,(x,y-13,z),"YZ"))
            add(rack, f"Hook_plate_{level+1}_{x:+}_{y:+}", endplate, GOLD)
            add(rack, f"Beam_lock_{level+1}_{x:+}_{y:+}", ring(5,0,13,(x,y-13,top-39),"YZ"), RED)
    for x in (-490,-350,-210,-70,70,210,350,490):
        deck = box(105,877,13,(x,71.5,top-6.5),3)
        for y in (-350,-175,0,175,350):
            slot = cq.Workplane("XY").slot2D(40,7,90).extrude(9,both=True).translate((x,y,top-7))
            deck = deck.cut(slot)
        add(rack, f"Slotted_deck_{level+1}_{x:+}", deck, ALLOY)
    # The supplied MWP001 conveyor uses 47 mm rollers. The tube, shaft and
    # bearing shoulders below follow the Interroll section, with project spans.
    for y in (-460,-404):
        roller_z = top - 23.5
        add(rack, f"Entry_roller_tube_{level+1}_{y:+}", ring(23.5,21.5,1080,(0,y,roller_z),"YZ"), ALLOY)
        add(rack, f"Entry_roller_shaft_{level+1}_{y:+}", ring(6,0,1150,(0,y,roller_z),"YZ"), STEEL)
        for x in (-529,529):
            add(rack, f"Entry_roller_bearing_{level+1}_{y:+}_{x:+}", ring(21.5,6,16,(x,y,roller_z),"YZ"), DARK)
    add(rack, f"Rear_stop_{level+1}", box(1100,22,26,(0,486,top+13),3), BLUE)
    add(rack, f"Label_channel_{level+1}", box(1150,8,29,(0,-511,top-32),2), DARK)
for i in range(11):
    add(rack, f"Rear_guard_wire_{i}", ring(3,0,1700,(-500+i*100,545,1036)), STEEL)
for z in range(280,1950,120):
    add(rack, f"Rear_guard_crosswire_{z}", ring(3,0,1110,(0,545,z),"YZ"), STEEL)
export(rack, "warehouse-rack")

def export_layout():
    """Draw the three dimensioned assembly envelopes in model space."""
    import ezdxf
    from ezdxf import units

    drawing = ezdxf.new("R2013")
    drawing.units = units.MM
    drawing.layers.new("OUTLINE", dxfattribs={"color": 7})
    drawing.layers.new("JOINTS", dxfattribs={"color": 4})
    model = drawing.modelspace()

    def outline(x, y, width, height, layer="OUTLINE"):
        model.add_lwpolyline(
            [(x, y), (x + width, y), (x + width, y + height), (x, y + height)],
            close=True, dxfattribs={"layer": layer},
        )

    def title(label, x, y, height=29):
        model.add_text(label, dxfattribs={"height": height, "insert": (x, y)})

    def dim(start, end, offset, angle=0):
        dimension = model.add_linear_dim(
            base=offset, p1=start, p2=end, angle=angle,
            override={"dimtxt": 22, "dimasz": 14, "dimgap": 8},
        )
        dimension.render()

    title("WAREHOUSE AMR / ASSEMBLY ENVELOPES / mm", 0, 2050, 42)
    title("TOP - CHASSIS", 0, 965)
    outline(0, 0, 580, 800)
    outline(100, 206, 380, 190, "JOINTS")
    outline(167, 394, 246, 420, "JOINTS")
    dim((0, 0), (580, 0), (0, -85))
    dim((580, 0), (580, 800), (665, 0), 90)

    title("FRONT - LIFT ASSEMBLY", 920, 1930)
    outline(920, 27, 580, 273)
    outline(1023.5, 300, 61, 1380, "JOINTS")
    outline(1335.5, 300, 61, 1380, "JOINTS")
    outline(1021.5, 1654, 377, 32)
    for center in (950, 1470):
        outline(center - 24, 0, 48, 196)
    dim((920, 0), (1500, 0), (920, -85))
    dim((1500, 0), (1500, 300), (1575, 0), 90)
    dim((1500, 0), (1398.5, 1686), (1665, 0), 90)
    dim((1054, 1620), (1366, 1620), (1054, 1770))
    title("312 mm guide centres", 1050, 1820, 23)

    title("SIDE - TELESCOPIC GRIPPER", 1960, 1930)
    outline(1960, 27, 800, 273)
    model.add_circle((2360, 98), 98)
    outline(2192.5, 300, 103, 1380, "JOINTS")
    outline(2348, 1044, 420, 27, "JOINTS")
    outline(2683, 1009, 27, 87)
    dim((1960, 0), (2760, 0), (1960, -85))
    title("Arm shown at an illustrative intermediate height.", 1960, 1740, 22)
    title("RACK BAY - FRONT", 3200, 1930)
    outline(3200, 0, 65, 2050)
    outline(4402, 0, 65, 2050)
    for top in (530,850,1170,1490):
        outline(3265, top-63, 1137, 63, "JOINTS")
    dim((3200, 0), (4467, 0), (3200, -85))
    dim((4467, 0), (4467, 2050), (4552, 0), 90)
    dim((4467, 530), (4467, 850), (4640, 530), 90)
    title("Chassis envelope reference: MiR250 published specifications.", 0, -200, 24)
    title("Lift and gripper: project CAD. Assembly envelopes for digital twin.", 0, -252, 24)
    drawing.saveas(OUT / "warehouse-amr-layout.dxf")


export_layout()
