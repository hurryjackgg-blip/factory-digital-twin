export function mountHallSafetySigns(T, hall, slogans) {
  const paint = (color, metalness, roughness) => new T.MeshStandardMaterial({ color, metalness, roughness });
  const steel = paint('#586876', .72, .34);
  const frame = paint('#182735', .54, .39);
  const panel = paint('#15242e', .25, .51);
  const ivory = paint('#f2ead5', .13, .44);
  const amber = paint('#f4ad4a', .33, .43);
  const hardware = paint('#a8b3ba', .72, .32);
  const slot = paint('#2b3840', .3, .65);

  function plate(width, height, cut, depth) {
    const x = width / 2;
    const y = height / 2;
    const outline = new T.Shape();
    outline.moveTo(-x + cut, -y);
    for (const [px, py] of [[x-cut,-y], [x,-y+cut], [x,y-cut], [x-cut,y],
      [-x+cut,y], [-x,y-cut], [-x,-y+cut]]) outline.lineTo(px, py);
    outline.closePath();
    return new T.ExtrudeGeometry(outline, { depth, bevelEnabled: false, steps: 1 });
  }

  for (const { suffix, wallName, rotation, width, height, centerY, centerX, centerZ, message } of [
    { suffix: 'Left', wallName: 'hall_end_left', rotation: Math.PI / 2,
      width: 4.65, height: .78, centerY: 3.54, centerZ: -.55 },
    { suffix: 'Rear', wallName: 'hall_back', rotation: 0,
      width: 9.55, height: 1.10, centerY: 4.02, centerX: -.65 },
    { suffix: 'Right', wallName: 'hall_end_right', rotation: -Math.PI / 2,
      width: 4.65, height: .78, centerY: 3.54, centerZ: -.55, message: '遵章操作　杜绝违章' },
  ]) {
    const source = slogans?.getObjectByName('Slogan_Safety_' + suffix);
    const wall = hall.getObjectByName(wallName);
    if ((!source && !message) || !wall) continue;

    const wallBox = new T.Box3().setFromObject(wall, true);
    const board = new T.Group();
    board.name = 'Safety_Sign_' + suffix;
    board.userData.Hall_Layer = 'envelope';
    board.userData.Hide_In_Cutaway = false;
    board.position.set(centerX ?? (rotation > 0 ? wallBox.max.x : wallBox.min.x), centerY, centerZ ?? wallBox.max.z);
    board.rotation.y = rotation;
    board.updateMatrixWorld(true);

    const edge = width / 2;
    const detailScale = height / 1.07;
    const add = (name, geometry, material, x, y, z) => {
      const part = new T.Mesh(geometry, material);
      part.name = name;
      part.position.set(x, y, z);
      board.add(part);
      return part;
    };
    const bar = (name, w, h, depth, material, x, y, z) =>
      add(name, new T.BoxGeometry(w, h, depth), material, x, y, z);

    add('Steel backplate', plate(width, height, .085, .025), steel, 0, 0, .003);
    add('Chamfered frame', plate(width - .035, height - .035, .075, .035), frame, 0, 0, .027);
    add('Enamel sign face', plate(width - .14, height - .14, .047, .012), panel, 0, 0, .061);
    bar('Amber upper trim', width - .39, .016, .008, amber, 0, height / 2 - .091, .075);
    bar('Steel lower trim', width - .39, .014, .008, steel, 0, -height / 2 + .091, .075);

    const iconX = -edge + .52 * detailScale;
    const shield = new T.Shape();
    shield.moveTo(-.18, .15);
    shield.lineTo(.18, .15);
    shield.lineTo(.17, -.035);
    shield.quadraticCurveTo(.16, -.13, 0, -.208);
    shield.quadraticCurveTo(-.16, -.13, -.17, -.035);
    shield.closePath();
    const emblem = add('Embossed safety shield', new T.ExtrudeGeometry(shield, {
      depth: .019, bevelEnabled: false, curveSegments: 8,
    }), amber, iconX, 0, .074);
    emblem.scale.set(detailScale, detailScale, 1);
    const checkA = bar('Shield check', .104, .042, .01, frame, iconX - .054 * detailScale, -.011 * detailScale, .098);
    const checkB = bar('Shield check', .173, .042, .01, frame, iconX + .041 * detailScale, .016 * detailScale, .098);
    checkA.scale.set(detailScale, detailScale, 1);
    checkB.scale.set(detailScale, detailScale, 1);
    checkA.rotation.z = -.74;
    checkB.rotation.z = .84;
    bar('Shield divider', .016, height - .34, .009, steel, -edge + .88 * detailScale, 0, .078);

    for (const sideX of [-1, 1]) {
      for (const sideY of [-1, 1]) {
        const x = sideX * (edge - .17);
        const y = sideY * (height / 2 - .155);
        const washer = add('Recessed mounting washer', new T.CylinderGeometry(.039, .039, .014, 16), steel, x, y, .077);
        washer.rotation.x = Math.PI / 2;
        const bolt = add('Steel screw head', new T.CylinderGeometry(.027, .027, .019, 12), hardware, x, y, .084);
        bolt.rotation.x = Math.PI / 2;
        bar('Screw slot', .037, .005, .004, slot, x, y, .095).rotation.z = sideX * .46;
      }
    }

    if (source) {
      const letters = new T.Group();
      const toBoard = board.matrixWorld.clone().invert();
      source.traverse(mesh => {
        if (!mesh.isMesh) return;
        const geometry = mesh.geometry.clone().applyMatrix4(toBoard.clone().multiply(mesh.matrixWorld));
        letters.add(new T.Mesh(geometry, ivory));
      });
      const text = new T.Box3().setFromObject(letters, true);
      if (text.isEmpty()) continue;
      const size = text.getSize(new T.Vector3());
      const textCenter = text.getCenter(new T.Vector3());
      const scale = Math.min((width - 1.31 * detailScale) / size.x, (height - .37 * detailScale) / size.y);
      letters.scale.set(scale, scale, .018 / size.z);
      letters.position.set(.32 * detailScale - textCenter.x * scale, -textCenter.y * scale, .073 - text.min.z * letters.scale.z);
      board.add(letters);
    } else {
      const lettering = document.createElement('canvas');
      lettering.width = 1536;
      lettering.height = 256;
      const context = lettering.getContext('2d');
      context.fillStyle = '#f2ead5';
      context.textAlign = 'center';
      context.textBaseline = 'middle';
      context.font = '700 170px "Microsoft YaHei", "PingFang SC", sans-serif';
      context.fillText(message, lettering.width / 2, lettering.height / 2, lettering.width - 32);
      const texture = new T.CanvasTexture(lettering);
      texture.colorSpace = T.SRGBColorSpace;
      add('Safety slogan lettering', new T.PlaneGeometry(width - 1.31 * detailScale, .59),
        new T.MeshStandardMaterial({ map: texture, alphaTest: .5, roughness: .44 }), .32 * detailScale, 0, .086);
    }
    hall.attach(board);
    source?.removeFromParent();
  }
}
