// 视觉检测工位（VISION-001）的三维可视化：
// 扫描光幕、检测框、相机闪光、结果标签，以及左上角的相机读数面板。
// 全部由时间轴驱动，暂停时画面冻结，方便截图和汇报。

const CELL = { x: 5.865, y: 2.1, z: -3.42 };
const IN_CELL = { x: .5, z: .6, y: 1.85 };
const BOX_HALF = .2;
const FLASH_COLOR = '#cfeaff';
const SCAN_COLOR = '#5ce3ff';
const PASS_COLOR = '#7dffc4';
const HOLD_COLOR = '#ffb84d';
const CAPTURE_TIMES = [.25, 1.15, 2.05];
const PASS_AT = 2.45;
const INSPECTION_OFFSET = [1.5, .85, 2.55];

function radialTexture(T, size = 128) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  const gradient = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  gradient.addColorStop(0, 'rgba(190,244,255,.98)');
  gradient.addColorStop(.42, 'rgba(92,227,255,.36)');
  gradient.addColorStop(1, 'rgba(70,180,235,0)');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, size, size);
  const texture = new T.CanvasTexture(canvas);
  texture.colorSpace = T.SRGBColorSpace;
  return texture;
}

function labelTexture(T, text, color) {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = 'rgba(9,26,36,.92)';
  ctx.fillRect(0, 0, 512, 128);
  ctx.strokeStyle = color;
  ctx.lineWidth = 4;
  ctx.strokeRect(2, 2, 508, 124);
  ctx.fillStyle = color;
  ctx.font = 'bold 58px "Microsoft YaHei", Arial, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(text, 256, 68);
  const texture = new T.CanvasTexture(canvas);
  texture.colorSpace = T.SRGBColorSpace;
  return texture;
}

// 12 条细长方体拼出的检测框：比 LineSegments 更醒目，不依赖 linewidth。
function boxEdgeGroup(T, size, thickness, material) {
  const group = new T.Group();
  const half = size / 2;
  const t = thickness;
  for (const sy of [-1, 1]) {
    for (const sz of [-1, 1]) {
      const edge = new T.Mesh(new T.BoxGeometry(size, t, t), material);
      edge.position.set(0, sy * half, sz * half);
      group.add(edge);
    }
  }
  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      const edge = new T.Mesh(new T.BoxGeometry(t, size, t), material);
      edge.position.set(sx * half, 0, sz * half);
      group.add(edge);
    }
  }
  for (const sx of [-1, 1]) {
    for (const sy of [-1, 1]) {
      const edge = new T.Mesh(new T.BoxGeometry(t, t, size), material);
      edge.position.set(sx * half, sy * half, 0);
      group.add(edge);
    }
  }
  return group;
}

function localPoint(T, production, world) {
  return production.worldToLocal(world.clone());
}

export function createVisionScan(T, { production, demo }) {
  const scanLine = production.getObjectByName('VIS_SCAN_LINE');
  const part = production.getObjectByName('Workpiece_·_料盘件_009-R10C05');
  if (!scanLine || !part) return null;
  production.updateMatrixWorld(true);

  const gate = scanLine.getWorldPosition(new T.Vector3());
  const cell = new T.Vector3(gate.x, CELL.y, gate.z);
  const localCell = localPoint(T, production, cell);

  const overlay = new T.Group();
  overlay.name = 'VisionScanOverlay';
  overlay.renderOrder = 30;
  production.add(overlay);

  const lightBar = production.getObjectByName('AQA-021-光源001');
  const lightWorld = lightBar?.getWorldPosition(new T.Vector3()) ?? cell.clone().add(new T.Vector3(0, .72, 0));

  // 光源罩到工件之间的锥形光幕：从任意角度看都成立，比单一水平面更直观。
  const coneHeight = Math.max(.42, lightWorld.y - cell.y);
  const cone = new T.Mesh(
    new T.ConeGeometry(.4, coneHeight, 28, 1, true),
    new T.MeshBasicMaterial({
      color: '#bfefff', transparent: true, opacity: .07, depthWrite: false,
      blending: T.AdditiveBlending, side: T.DoubleSide,
    }),
  );
  cone.position.copy(localPoint(T, production, cell.clone().add(new T.Vector3(0, coneHeight / 2, 0))));
  cone.renderOrder = 29;
  cone.visible = false;
  overlay.add(cone);

  // 自下而上逐层扫描的光环，暂停时定格在对应相位。
  // 工件托板是白色，这里用常规混合而不是加色混合，否则青色会被背景吃掉。
  const scanRings = Array.from({ length: 3 }, () => {
    const mesh = new T.Mesh(
      new T.TorusGeometry(BOX_HALF * .82, .007, 6, 44),
      new T.MeshBasicMaterial({
        color: '#0fb9dc', transparent: true, opacity: 0, depthWrite: false, depthTest: false,
      }),
    );
    mesh.rotation.x = -Math.PI / 2;
    mesh.renderOrder = 33;
    mesh.visible = false;
    overlay.add(mesh);
    return mesh;
  });

  const boxMaterial = new T.MeshBasicMaterial({ color: HOLD_COLOR, transparent: true, opacity: .95, depthTest: false });
  const brackets = boxEdgeGroup(T, BOX_HALF * 2, .008, boxMaterial);
  brackets.position.copy(localCell);
  brackets.renderOrder = 32;
  brackets.visible = false;
  overlay.add(brackets);

  const ringMaterial = new T.MeshBasicMaterial({ color: HOLD_COLOR, transparent: true, opacity: .7, depthTest: false });
  const ring = new T.Mesh(new T.TorusGeometry(BOX_HALF * 1.2, .0045, 8, 48), ringMaterial);
  ring.rotation.x = -Math.PI / 2;
  ring.renderOrder = 31;
  ring.visible = false;
  overlay.add(ring);

  const flashTexture = radialTexture(T);
  const flashes = [lightBar, ...['AQA-021-PG_Flea2-1', 'AQA-021-PG_Flea2-2'].map(name => production.getObjectByName(name))]
    .filter(Boolean)
    .map(object => {
      const sprite = new T.Sprite(new T.SpriteMaterial({
        map: flashTexture, color: FLASH_COLOR, transparent: true, opacity: 0,
        depthWrite: false, blending: T.AdditiveBlending,
      }));
      sprite.position.copy(localPoint(T, production, object.getWorldPosition(new T.Vector3())));
      sprite.scale.setScalar(.3);
      sprite.renderOrder = 33;
      overlay.add(sprite);
      return sprite;
    });

  const flashLight = new T.PointLight('#d7f2ff', 0, 3.2, 2);
  flashLight.position.copy(localPoint(T, production, cell.clone().add(new T.Vector3(0, .55, 0))));
  overlay.add(flashLight);

  const stateLabels = {
    hold: labelTexture(T, '检测中', HOLD_COLOR),
    complete: labelTexture(T, demo ? '合格 PASS' : '扫描结束', PASS_COLOR),
  };
  const label = new T.Sprite(new T.SpriteMaterial({
    map: stateLabels.hold, transparent: true, opacity: .96, depthTest: false,
  }));
  label.scale.set(.44, .11, 1);
  label.position.copy(localCell).add(new T.Vector3(0, .3, 0));
  label.renderOrder = 34;
  label.visible = false;
  overlay.add(label);

  const hud = document.getElementById('visionHud');
  const feed = document.getElementById('visionFeed');
  const feedCtx = feed?.getContext('2d');
  const hudState = document.getElementById('visionState');
  const hudScore = document.getElementById('visionScore');
  const hudCycle = document.getElementById('visionCycle');
  const hudDefects = document.getElementById('visionDefects');

  let dwellStart = null;
  let shown = false;
  let result = 'hold';
  let pinned = false;
  let dismissed = false;
  let reading = null;
  let lastReadingKey;
  document.getElementById('visionSource').textContent = demo ? '扫描演示' : '随产线同步 · 模拟画面';
  const modeLink = document.getElementById('visionModeLink');
  if (demo) {
    modeLink.href = '/twin?device=VISION_001';
    modeLink.textContent = '返回实时检测 ↗';
  }

  function inCell(position) {
    return Boolean(position)
      && Math.abs(position.x - cell.x) < IN_CELL.x
      && Math.abs(position.z - cell.z) < IN_CELL.z
      && position.y > IN_CELL.y;
  }

  function partPosition() {
    if (!part) return null;
    part.updateWorldMatrix(true, false);
    return part.getWorldPosition(new T.Vector3());
  }

  function hide() {
    cone.visible = false;
    for (const mesh of scanRings) {
      mesh.visible = false;
      mesh.material.opacity = 0;
    }
    brackets.visible = false;
    ring.visible = false;
    label.visible = false;
    for (const sprite of flashes) sprite.material.opacity = 0;
    flashLight.intensity = 0;
    shown = false;
    dwellStart = null;
    renderPanel();
  }

  function renderPanel() {
    const visible = (pinned || shown) && !dismissed;
    hud.hidden = !visible;
    document.getElementById('vision').setAttribute('aria-expanded', String(visible));
    if (!visible) return;
    const complete = shown && result === 'complete';
    hudState.textContent = complete ? (demo ? '合格 PASS' : '扫描结束')
      : shown ? '检测中' : demo ? '等待工件进入' : reading?.status ?? '等待设备遥测';
    hudState.dataset.state = complete ? 'pass' : 'hold';
    const { passRate, cycleTime, defects } = reading ?? {};
    hudScore.textContent = demo && complete ? '演示置信度 99.7%'
      : Number.isFinite(passRate) ? '工位合格率 ' + passRate.toFixed(2) + '%' : '—';
    hudCycle.textContent = demo && complete ? '1.8 s'
      : Number.isFinite(cycleTime) ? cycleTime.toFixed(1) + ' s' : '—';
    hudDefects.textContent = demo && complete ? '0' : Number.isFinite(defects) ? String(defects) : '—';
    if (!shown) {
      feedCtx?.clearRect(0, 0, feed.width, feed.height);
      if (feedCtx) {
        feedCtx.fillStyle = '#b2d6e2';
        feedCtx.font = '14px "Microsoft YaHei", sans-serif';
        feedCtx.fillText('等待工件进入检测位', 14, 25);
      }
    }
  }

  function updateReading(next) {
    const key = JSON.stringify(next);
    if (key === lastReadingKey) return;
    lastReadingKey = key;
    reading = next;
    renderPanel();
  }

  function setOpen(open, next = reading) {
    pinned = open;
    dismissed = !open && shown;
    updateReading(next);
    renderPanel();
  }

  function cameraFrame() {
    return { target: cell.clone(), position: cell.clone().add(new T.Vector3(...INSPECTION_OFFSET)) };
  }

  function findEntry(from, to, seek) {
    for (let seconds = from; seconds <= to; seconds += .2) {
      seek(seconds);
      if (inCell(partPosition())) return seconds;
    }
    return null;
  }

  function drawFeed(progress, done) {
    if (!feedCtx) return;
    const { width, height } = feed;
    feedCtx.fillStyle = '#08161f';
    feedCtx.fillRect(0, 0, width, height);
    feedCtx.strokeStyle = 'rgba(92,227,255,.16)';
    feedCtx.lineWidth = 1;
    for (let x = 0; x <= width; x += 22) {
      feedCtx.beginPath();
      feedCtx.moveTo(x, 0);
      feedCtx.lineTo(x, height);
      feedCtx.stroke();
    }
    for (let y = 0; y <= height; y += 22) {
      feedCtx.beginPath();
      feedCtx.moveTo(0, y);
      feedCtx.lineTo(width, y);
      feedCtx.stroke();
    }
    // 工件轮廓
    feedCtx.fillStyle = 'rgba(178,214,226,.82)';
    feedCtx.strokeStyle = 'rgba(214,240,248,.9)';
    feedCtx.lineWidth = 2;
    feedCtx.beginPath();
    feedCtx.roundRect?.(width / 2 - 42, height / 2 - 26, 84, 52, 6);
    if (!feedCtx.roundRect) feedCtx.rect(width / 2 - 42, height / 2 - 26, 84, 52);
    feedCtx.fill();
    feedCtx.stroke();
    feedCtx.fillStyle = 'rgba(12,32,42,.55)';
    feedCtx.fillRect(width / 2 - 20, height / 2 - 10, 40, 20);
    // 扫描带
    if (!done) {
      const y = 14 + progress * (height - 28);
      const gradient = feedCtx.createLinearGradient(0, y - 12, 0, y + 12);
      gradient.addColorStop(0, 'rgba(92,227,255,0)');
      gradient.addColorStop(.5, 'rgba(92,227,255,.85)');
      gradient.addColorStop(1, 'rgba(92,227,255,0)');
      feedCtx.fillStyle = gradient;
      feedCtx.fillRect(0, y - 12, width, 24);
    }
    // 检测框
    const color = done ? PASS_COLOR : HOLD_COLOR;
    feedCtx.strokeStyle = color;
    feedCtx.lineWidth = 2;
    const x0 = width / 2 - 54;
    const y0 = height / 2 - 38;
    const w = 108;
    const h = 76;
    const arm = 14;
    for (const [cx, cy, dx, dy] of [[x0, y0, 1, 1], [x0 + w, y0, -1, 1], [x0, y0 + h, 1, -1], [x0 + w, y0 + h, -1, -1]]) {
      feedCtx.beginPath();
      feedCtx.moveTo(cx + dx * arm, cy);
      feedCtx.lineTo(cx, cy);
      feedCtx.lineTo(cx, cy + dy * arm);
      feedCtx.stroke();
    }
    feedCtx.fillStyle = color;
    feedCtx.font = 'bold 15px Consolas, monospace';
    feedCtx.fillText(done ? (demo ? 'OK  PASS' : 'SCAN COMPLETE') : 'SCANNING', 10, 20);
    feedCtx.fillStyle = 'rgba(164,201,214,.9)';
    feedCtx.font = '12px Consolas, monospace';
    feedCtx.fillText('AX-001', 10, height - 10);
    feedCtx.fillStyle = 'rgba(120,168,186,.75)';
    if (demo && done) feedCtx.fillText('0 defect', width - 74, height - 10);
  }

  function update(seconds, mainRange) {
    const position = mainRange ? partPosition() : null;
    if (!inCell(position)) {
      if (shown) {
        dismissed = false;
        hide();
      }
      return;
    }
    if (!shown || seconds < dwellStart) {
      shown = true;
      dwellStart = seconds;
      renderPanel();
    }
    const elapsed = Math.max(0, seconds - dwellStart);
    const done = elapsed >= PASS_AT;
    if (done !== (result === 'complete')) {
      result = done ? 'complete' : 'hold';
      label.material.map = stateLabels[result];
      label.material.needsUpdate = true;
      boxMaterial.color.set(done ? PASS_COLOR : HOLD_COLOR);
      ringMaterial.color.set(done ? PASS_COLOR : HOLD_COLOR);
      renderPanel();
    }

    // 光幕随扫描节拍呼吸；扫描光环自下而上逐层扫过工件。
    const localPart = localPoint(T, production, position);
    cone.material.opacity = done ? .05 : .08 + .05 * (0.5 + 0.5 * Math.sin(elapsed * 7));
    cone.visible = true;
    const halfHeight = .075;
    scanRings.forEach((mesh, index) => {
      const phase = (elapsed * 1.3 + index / scanRings.length) % 1;
      mesh.position.set(localPart.x, localPart.y - halfHeight + phase * (halfHeight * 2 + .05), localPart.z);
      mesh.material.opacity = done ? 0 : .55 + (1 - phase) * .45;
      mesh.visible = !done;
    });

    // 检测框与定位光环跟随工件，抓拍时刻做一次轻微呼吸。
    brackets.position.copy(localPart);
    brackets.scale.setScalar(done ? 1 : 1 + .06 * Math.sin(elapsed * 11));
    ring.position.copy(localPart).add(new T.Vector3(0, -.09, 0));
    ring.scale.setScalar(done ? 1 : 1 + .12 * Math.sin(elapsed * 9));
    label.position.copy(localPart).add(new T.Vector3(0, .3, 0));
    brackets.visible = true;
    ring.visible = true;
    label.visible = true;

    let flash = 0;
    for (const at of CAPTURE_TIMES) {
      const delta = Math.abs(elapsed - at);
      if (delta < .18) flash = Math.max(flash, 1 - delta / .18);
    }
    for (const sprite of flashes) {
      sprite.material.opacity = flash * .95;
      sprite.scale.setScalar(.26 + flash * .2);
    }
    flashLight.intensity = flash * 7;

    if (!hud.hidden) drawFeed(done ? 1 : Math.min(1, elapsed / PASS_AT), done);
  }

  function dispose() {
    overlay.traverse(object => {
      object.geometry?.dispose();
      const materials = Array.isArray(object.material) ? object.material : [object.material];
      for (const material of materials) {
        material?.map?.dispose();
        material?.dispose();
      }
    });
    overlay.removeFromParent();
  }

  return { update, updateReading, setOpen, cameraFrame, findEntry, dispose };
}
