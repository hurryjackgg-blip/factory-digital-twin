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
