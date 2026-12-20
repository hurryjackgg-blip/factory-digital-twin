// v46 retains both CNC nodes. The v43 delivery provides their missing translation keys.
const cncTracks = [
  { name: "21-300 Spindle Assembly动作", node: "21-300 Spindle Assembly",
    frames: [1, 1035, 1070, 1082, 1096, 1108, 1122, 1145, 1195, 1450],
    positions: [[0.06, 0.0, 0], [0.06, 0.26, 0], [0.06, 0.26, 0], [-0.005, 0.26, 0], [0.06, 0.26, 0], [-0.005, 0.26, 0], [0.06, 0.26, 0], [0.06, 0.26, 0], [0.06, 0.0, 0], [0.06, 0.0, 0]] },
  { name: "21-410-001 Table动作", node: "21-410-001 Table",
    frames: [1, 900, 960, 985, 1025, 1160, 1200, 1260, 1300, 1450],
    positions: [[-0.01, 0.1225, 0], [-0.01, 0.1225, 0], [-0.91, 0.1225, 0], [-0.91, 0.1225, 0], [-0.01, 0.1225, 0], [-0.01, 0.1225, 0], [-0.91, 0.1225, 0], [-0.91, 0.1225, 0], [-0.01, 0.1225, 0], [-0.01, 0.1225, 0]] },
];

export function restoreCncMotion(T, root, clips) {
  for (const { name, node, frames, positions } of cncTracks) {
    const target = root.getObjectByName(node);
    if (!target || clips.some(clip => clip.tracks.some(track => track.name === target.name + '.position'))) continue;
    const times = frames.map(frame => frame / 24);
    const values = positions.flat();
    const track = new T.VectorKeyframeTrack(target.name + '.position', times, values);
    // The source cubic spline has zero in/out tangents at every key.
    track.createInterpolant = function (result) {
      return new class extends T.Interpolant {
        copySampleValue_(index) {
          const offset = index * 3;
          for (let axis = 0; axis < 3; axis++) this.resultBuffer[axis] = this.sampleValues[offset + axis];
          return this.resultBuffer;
        }
        interpolate_(right, start, time, end) {
          const blend = T.MathUtils.smoothstep(time, start, end);
          const offset = right * 3;
          for (let axis = 0; axis < 3; axis++) {
            this.resultBuffer[axis] = T.MathUtils.lerp(this.sampleValues[offset + axis - 3], this.sampleValues[offset + axis], blend);
          }
          return this.resultBuffer;
        }
      }(this.times, this.values, 3, result);
    };
    clips.push(new T.AnimationClip(name, -1, [track]));
  }
}

// The v46 chuck shares its loading space with the robot's fingers. Keep all
// three jaws clear until the gripper lifts away, and open before it returns.
export function fitChuckHandoff(T, clips) {
  const deliveredFrames = [1, 460, 500, 545, 575, 830, 850, 950, 980, 1450];
  const handoffFrames = [1, 460, 500, 645, 677, 775, 813, 888, 920, 1450];
  const tracks = clips.flatMap(clip => clip.tracks)
    .filter(track => /^FIX_Jaw_[1-3]\.position$/.test(track.name));
  const splineStride = 9;
  const valueOffset = 3;
  if (new Set(tracks.map(track => track.name)).size !== 3 || tracks.length !== 3 ||
      tracks.some(track => !track.createInterpolant.isInterpolantFactoryMethodGLTFCubicSpline ||
        track.values.length !== deliveredFrames.length * splineStride ||
        track.times.length !== deliveredFrames.length ||
        deliveredFrames.some((frame, index) => Math.abs(track.times[index] * 24 - frame) > .001))) return;

  for (const track of tracks) {
    const closed = new T.Vector3().fromArray(track.values, valueOffset);
    const open = new T.Vector3().fromArray(track.values, 2 * splineStride + valueOffset);
    const clearance = open.clone().sub(closed).setLength(.04);
    const position = new T.Vector3();
    for (const key of [2, 3, 6, 7]) {
      const offset = key * splineStride + valueOffset;
      position.fromArray(track.values, offset).add(clearance).toArray(track.values, offset);
    }
    track.times.set(handoffFrames.map(frame => frame / 24));
  }
}

export function fitCncTableSupport(T, root) {
  const table = root.getObjectByName('21-410-001_Table');
  const axis = table?.parent;
  if (!axis) return;
  const rails = axis.children.filter(part => /^HSR30LR1154020_Rail(?:00[1-9])?$/.test(part.name));
  const blocks = axis.children.filter(part => /^LM_Block_-_HSR30LRSSB-M6F00[4-7]$/.test(part.name));
  const covers = axis.children.filter(part => /^21-410-006_Table_Side_Cover(?:001)?$/.test(part.name));
  const endCover = axis.getObjectByName('Telescopic_Cover_Box_6_(X_Axis)001');
  const slide = axis.getObjectByName('21-410-002_X_Axis_Slide');
  const slideMaterial = slide?.isMesh ? slide.material : slide?.children.find(part => part.isMesh)?.material;
  if (rails.length !== 2 || blocks.length !== 4 || covers.length !== 2 || !slideMaterial) return;

  axis.updateWorldMatrix(true, true);
  // Install the two pairs under the table's mounting pads, then carry them
  // with the table through the original 0.90 m X-axis stroke.
  const center = part => axis.worldToLocal(new T.Box3().setFromObject(part, true).getCenter(new T.Vector3()));
  for (const block of blocks) {
    const point = center(block);
    const x = /00[45]$/.test(block.name) ? .205 : -.205;
    const shift = x - point.x;
    for (const fastener of [...axis.children]) {
      if (!/^(?:socket_head_cap_screw_.*M8_x_35|spring_lock_washers)/.test(fastener.name)) continue;
      const bolt = center(fastener);
      if (bolt.y < .042 || bolt.y > .075 || Math.abs(bolt.x - point.x) > .055 ||
          Math.abs(bolt.z - point.z) > .035) continue;
      fastener.position.x += shift;
      table.attach(fastener);
    }
    block.position.x += shift;
    const pad = new T.Mesh(new T.BoxGeometry(.12, .017, .058), slideMaterial);
    pad.name = 'X-axis bearing mounting plate';
    pad.position.set(x, .053, point.z);
    axis.add(pad);
    table.attach(block);
    table.attach(pad);
  }
  covers.forEach(cover => table.attach(cover));
  for (const screw of axis.children.filter(part => /^socket_head_cap_screw_.*M5_x_10/.test(part.name))) {
    const point = center(screw);
    if (point.y < .14 || Math.abs(Math.abs(point.z) - .20) > .015) continue;
    screw.position.x += .29;
    table.attach(screw);
  }

  // The authored drive sits inside the swept underside of the table.
  // Recess the centered screw, motor and bearing assembly together.
  for (const part of axis.children) {
    if (/^(?:21-410-002_|21-410-008_|HSR|LM_Block_)/.test(part.name)) continue;
    const point = center(part);
    if (Math.abs(point.z) < .12 && point.y >= -.10 && point.y <= .08) part.position.y -= .12;
  }

  // Extend the stationary rail bed towards the loading station so both pairs
  // stay engaged at full travel. Retain the original rail section and caps.
  const oldEnd = -.81;
  const extension = .41;
  const carrier = new T.Mesh(new T.BoxGeometry(.58, .17, .46), slideMaterial);
  carrier.name = 'X-axis rail bed extension';
  carrier.position.set(-.95, -.145, 0);
  axis.add(carrier);
  for (const rail of rails) {
    const seat = new T.Mesh(new T.BoxGeometry(.55, .06, .031), slideMaterial);
    seat.name = 'X-axis guide support';
    seat.position.set(-.935, -.03, rail.position.z);
    axis.add(seat);
  }
  const vertex = new T.Vector3();
  for (const rail of rails) {
    rail.geometry = rail.geometry.clone();
    const positions = rail.geometry.attributes.position;
    for (let i = 0; i < positions.count; i++) {
      vertex.fromBufferAttribute(positions, i);
      const x = vertex.x + rail.position.x;
      vertex.x -= extension * (1 - T.MathUtils.smoothstep(x, oldEnd + .025, -.20));
      positions.setXYZ(i, vertex.x, vertex.y, vertex.z);
    }
    positions.needsUpdate = true;
    rail.geometry.computeVertexNormals();
    rail.geometry.computeBoundingBox();
    rail.geometry.computeBoundingSphere();
  }
  if (endCover) endCover.parent.position.x -= .565;
}

export function seatCncWorkpiece(T, root, clips) {
  const workpiece = root.getObjectByName('Workpiece_·_料盘件_009-R10C05');
  const track = clips.find(clip => clip.name === 'PART_009-R10C05_全流程')
    ?.tracks.find(track => track.name === workpiece?.name + '.position');
  if (!track?.createInterpolant.isInterpolantFactoryMethodGLTFCubicSpline || track.times.length !== 1019) return;

  // The underside of the upright part is 12.5 mm above the T-slot lands
  // during the dwell. Blend out the gap only once the robot releases it.
  workpiece.parent.updateWorldMatrix(true, false);
  const parentScaleY = new T.Vector3().setFromMatrixColumn(workpiece.parent.matrixWorld, 1).length();
  const verticalOffset = .0125 / parentScaleY;
  for (let i = 0; i < track.times.length; i++) {
    const frame = track.times[i] * 24;
    if (frame < 981 || frame > 1251) continue;
    const contact = T.MathUtils.smoothstep(frame, 981, 985) * (1 - T.MathUtils.smoothstep(frame, 1241, 1251));
    track.values[i * 9 + 4] -= contact * verticalOffset;
  }
}
