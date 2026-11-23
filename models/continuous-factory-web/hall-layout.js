/**
 * hall-layout.js
 *
 * 方案 B 厂房（42m×12m，右侧带 10m 办公区）替换原厂房后的布局标定。
 *
 * 原 cell.js 在加载 factory-hall-active.glb 后会调用本函数，让厂房在
 * 设备选择与相机包围盒注册之前完成缩放/平移。
 *
 * 生产主线（含 16 工位料仓、七工位装配、输送线）大致位于 x=-8.6~8m、
 * z=-3.3~3.7m。B 厂房主车间长 32m、宽 12m，右侧 10m 为办公区，
 * 因此不能按整栋中心对齐，而要按“主车间中心”对齐生产主线：
 *   - 整体缩放 0.70，主车间约 22.4m×8.4m，刚好罩住主线并留出巡检通道；
 *   - 主车间中心（模型局部 x=-5m）平移到场景 x=0；
 *   - 办公区留在主线右侧，不压设备。
 */

const HALL_SCALE = 0.70;
const WORKSHOP_CENTER_LOCAL_X = -5;
const HALL_OFFSET_X = -WORKSHOP_CENTER_LOCAL_X * HALL_SCALE;

/**
 * @param {object} T three.js 命名空间（由 cell.js 传入）
 * @param {object} hallRoot 厂房资产根节点（Object3D）
 */
export function fitProductionHall(T, hallRoot) {
  if (!hallRoot || typeof hallRoot.scale !== 'object') return;

  hallRoot.scale.setScalar(HALL_SCALE);
  hallRoot.position.set(HALL_OFFSET_X, 0, 0);
  hallRoot.rotation.set(0, 0, 0);
  hallRoot.updateMatrixWorld(true);

  if (typeof console !== 'undefined' && console.debug) {
    console.debug('[hall-layout] 方案B厂房按 0.70 缩放，主车间中心对齐生产主线');
  }
}

export default fitProductionHall;


