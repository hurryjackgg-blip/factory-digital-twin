/**
 * hall-layout.js —— 本地补丁文件（上游缺失）
 *
 * 背景（2026-11-19 实测）：
 *   上游提交 d12ffe9「三维模型页面显示调整v1.2」在 cell.js 里加了
 *       import {fitProductionHall} from './hall-layout.js';
 *   并在厂房资产注册成功后调用
 *       if (key === 'hall') fitProductionHall(T, sceneRoot);
 *   但**这个文件从来没有被提交过**——git 全历史（含所有分支）都查不到 hall-layout.js，
 *   结果 ES module 图解析失败，cell.js 一行都不会执行，
 *   页面永远停在「正在构建车间视图 / 加载设备、工件与工序…」。
 *
 * 本文件的定位：
 *   让模块图能解析、先把三维跑起来。函数按名字推测是给新厂房 CAD 套一套"紧凑布局"
 *   （原注释：Apply the compact building layout before selection and camera bounds are registered），
 *   上游实现未知，所以这里**不做任何几何改动**，保持 11-15 之前的行为。
 *
 * 如果之后拿到上游真正的 hall-layout.js，直接覆盖本文件即可（本文件未进 git）。
 */

/**
 * @param {object} T   three.js 命名空间（由 cell.js 传入，避免本文件再引一次依赖）
 * @param {object} hallRoot 厂房资产的根节点（Object3D）
 * @returns {void}
 */
export function fitProductionHall(T, hallRoot) {
  if (!hallRoot || typeof hallRoot.traverse !== 'function') return;
  // 有意保持空实现：占位以恢复模块解析，避免擅自猜测上游的布局参数。
  if (typeof console !== 'undefined' && console.debug) {
    console.debug('[hall-layout] 本地占位实现，未调整厂房布局');
  }
}

export default fitProductionHall;
