// v43-render-fx.js — optional render upgrade for the v43 page (vendored three r180).
// Keeps the existing dirty-flag render loop: only the draw call changes
// (renderer.render -> EffectComposer with RenderPass + GTAO + subtle bloom + OutputPass).
// Shadows: the existing key DirectionalLight casts PCFSoft shadows; equipment casts+receives,
// hall shell only receives (so the roof does not black out the interior).
//
// Expensive effects can be enabled independently with ?ao=1, ?shadows=1 or
// ?bloom=1. The regular workbench renders directly by default.
import * as T from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

export function readRenderOptions() {
  const qs = new URLSearchParams(location.search);
  const ao = qs.get('ao') === '1';
  const bloom = qs.get('bloom') === '1';
  return {
    composer: qs.get('fx') === '1' || (qs.get('fx') !== '0' && (ao || bloom)),
    shadows: qs.get('shadows') === '1',
    ao,
    bloom,
  };
}

export function configureShadowLight(renderer, light) {
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  light.castShadow = true;
  const shadow = light.shadow;
  shadow.mapSize.set(2048, 2048);
  const cam = shadow.camera;
  // hall is ~42 m x 12 m, equipment up to ~8 m tall -> ortho box around the whole hall
  cam.left = -26; cam.right = 26; cam.top = 24; cam.bottom = -24;
  cam.near = 0.5; cam.far = 70;
  cam.updateProjectionMatrix();
  shadow.bias = -0.0004;
  shadow.normalBias = 0.05;
}

export function markShadows(root, cast, receive) {
  root.traverse(obj => {
    if (obj.isMesh) {
      obj.castShadow = cast;
      obj.receiveShadow = receive;
    }
  });
}

export function createRenderFX(renderer, scene, camera, opts = {}) {
  const { width, height, useAO = true, useBloom = true } = opts;
  const pr = renderer.getPixelRatio();
  const rt = new T.WebGLRenderTarget(
    Math.max(2, Math.round(width * pr)),
    Math.max(2, Math.round(height * pr)),
    { type: T.HalfFloatType, samples: 4 },   // WebGL2 MSAA: antialias survives the composer
  );
  rt.texture.name = 'V43FX.rt1';
  const composer = new EffectComposer(renderer, rt);
  composer.setPixelRatio(pr);
  composer.setSize(width, height);
  composer.addPass(new RenderPass(scene, camera));

  if (useAO) {
    const aoPass = new GTAOPass(scene, camera, width * pr, height * pr, undefined, {
      radius: 0.5,
      distanceExponent: 1.0,
      thickness: 1.0,
      scale: 1.0,
      samples: 16,
      distanceFallOff: 1.0,
      screenSpaceRadius: false,
    }, {
      lumaPhi: 10,
      depthPhi: 2,
      normalPhi: 3,
      radius: 4,
      radiusExponent: 1,
      rings: 2,
      samples: 16,
    });
    aoPass.output = GTAOPass.OUTPUT.Default;
    aoPass.blendIntensity = 0.45;
    composer.addPass(aoPass);
  }

  if (useBloom) {
    // opt-in only: threshold well above the lit white walls (HDR linear), low strength
    const bloomPass = new UnrealBloomPass(new T.Vector2(width, height), 0.10, 0.35, 2.2);
    composer.addPass(bloomPass);
  }

  composer.addPass(new OutputPass());

  return {
    composer,
    render(delta) { composer.render(delta); },
    setSize(w, h) { composer.setSize(w, h); },
    dispose() {
      for (const pass of composer.passes) pass.dispose();
      composer.dispose();
    },
  };
}
