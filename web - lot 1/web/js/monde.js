/* MONDE.JS : charge un lieu 3D (géométrie, lumière précalculée, collisions). */
import * as THREE from 'three';
import { GLTFLoader } from '../lib/loaders/GLTFLoader.js';

const chargeur = new GLTFLoader(), images = new THREE.TextureLoader(), textures = {};
// taille réelle (en mètres) d'un motif, relief
const TUILES = { brique: [1.92, 1], parquet: [2.4, .6], carrelage: [2, .5], platre: [3, .5], beton: [3.5, .6], asphalte: [2.2, 1], bois: [1.6, .5], cuir: [.7, .5], metal: [1.4, .35], tapis: [.9, .6] };
// limites des pièces [xmin, xmax, zmin, zmax, hauteur] pour garder la caméra à l'intérieur
const PIECES = {
  appartement: [[-4.3, 4.3, -3.8, 3.8, 3.1]], commissariat: [[-5.8, 4.8, -4.8, 4.8, 2.95], [5.2, 8.8, -3.2, 2.2, 2.95]],
  ruelle: [[-3.45, 3.45, -16, 6, 8]], entrepot: [[-7.7, 7.7, -7.8, 7.6, 5.8]], bar: [[-4.75, 4.75, -4.35, 4.3, 3.05]],
};
const AMBIANCE = { appartement: { env: 1.9, ciel: 1.1, fond: '#8c98a4', cle: [-3, 3, .6], force: 2.4, teinte: '#e4ecf5' }, commissariat: { env: 1.9, ciel: 1.0, fond: '#7f8b94', cle: [-1.5, 4, 1], force: 2.2, teinte: '#eef6f0' }, ruelle: { env: 1.5, ciel: 1.0, fond: '#9aa6b2', cle: [.6, 5, -1], force: 2.3, teinte: '#dfe8f5', brume: [9, 60] }, entrepot: { env: 2.1, ciel: 1.5, fond: '#59646e', cle: [-3, 4, -1.4], force: 2.6, teinte: '#e2ebf6' }, bar: { env: 3.2, ciel: 1.4, fond: '#6f7c88', cle: [-3, 3, 1], force: 2.4, teinte: '#f2e8da' } };

function tuile(nom, normale) {
  const c = nom + (normale ? '_n' : ''); if (textures[c]) return textures[c];
  const t = images.load(`textures/${c}.jpg`); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.flipY = false; t.anisotropy = 8; t.repeat.setScalar(1 / TUILES[nom][0]); if (!normale) t.colorSpace = THREE.SRGBColorSpace; return textures[c] = t;
}
/* Les décors ont déjà leur lumière : on retire le calcul des lampes dynamiques de leur matériau. */
const C = THREE.ShaderChunk.lights_fragment_begin, SANS_LAMPES = C.slice(0, C.indexOf('#if ( NUM_POINT_LIGHTS > 0 )')) + C.slice(C.indexOf('#if defined( RE_IndirectDiffuse )')).replace(/#if \( NUM_HEMI_LIGHTS > 0 \)[\s\S]*?#endif/, '');
const CARTES = THREE.ShaderChunk.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometryNormal );', '');
function fige(m) { m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_begin>', SANS_LAMPES).replace('#include <lights_fragment_maps>', CARTES); }; m.customProgramCacheKey = () => 'fige'; return m; }

export class Monde {
  constructor(rendu, scene) { this.rendu = rendu; this.scene = scene; this.pmrem = new THREE.PMREMGenerator(rendu); this.groupe = null; this.cache = {};
    this.cle = new THREE.DirectionalLight('#fff', 1.4); this.cle.castShadow = true; this.cle.shadow.mapSize.set(1024, 1024); this.cle.shadow.radius = 5; this.cle.shadow.bias = -.0006; this.cle.shadow.normalBias = .03; const k = this.cle.shadow.camera; k.left = k.bottom = -4.5; k.right = k.top = 4.5; k.near = .5; k.far = 16; scene.add(this.cle, this.cle.target);
    this.ciel = new THREE.HemisphereLight('#dfe8f2', '#6d655a', 1); scene.add(this.ciel);
    this.ombre = new THREE.Mesh(new THREE.PlaneGeometry(40, 60), new THREE.ShadowMaterial({ opacity: .42, depthWrite: false })); this.ombre.rotation.x = -Math.PI / 2; this.ombre.position.y = .031; this.ombre.receiveShadow = true; this.ombre.renderOrder = 1; scene.add(this.ombre); }
  async charger(nom) {
    const d = this.cache[nom] ??= await this.lire(nom); if (this.groupe) this.scene.remove(this.groupe); this.nom = nom; this.info = d.info; this.groupe = d.groupe; this.scene.add(d.groupe); const a = this.amb = AMBIANCE[nom];
    this.scene.background = new THREE.Color(a.fond); this.scene.fog = a.brume ? new THREE.Fog(a.fond, ...a.brume) : null; this.cle.color.set(a.teinte); this.cle.intensity = a.force; this.ciel.intensity = a.ciel; this.pieces = PIECES[nom]; this.scene.environment = d.env; this.scene.environmentIntensity = a.env; this.gyro = d.gyro;
  }
  async lire(nom) {
    const [g, info, lum] = await Promise.all([chargeur.loadAsync(`decors/${nom}.glb`), fetch(`decors/${nom}.json`).then(r => r.json()), images.loadAsync(`decors/${nom}_lumiere.jpg`)]);
    lum.flipY = false; lum.channel = 1; lum.colorSpace = THREE.SRGBColorSpace; lum.anisotropy = 4; const groupe = new THREE.Group(), refl = [];
    g.scene.traverse(o => {
      if (!o.isMesh) return; const s = o.material, [type, n] = s.name.split('|'), p = { name: s.name, color: s.color, roughness: s.roughness, metalness: s.metalness, side: THREE.DoubleSide };
      if (type === 'ville') { const t = images.load('textures/ville.jpg'); t.wrapS = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.repeat.set(.16, .2); o.material = new THREE.MeshBasicMaterial({ map: t, side: THREE.DoubleSide, color: '#dfe6ee', fog: false, toneMapped: true }); o.material.color.multiplyScalar(1.9); t.flipY = false; t.repeat.y = -.2; return; }
      if (type === 'lumiere') { o.material = new THREE.MeshBasicMaterial({ color: s.emissive.clone().multiplyScalar(Math.min(6, 1 + (s.emissiveIntensity ?? 1) * .5)), side: THREE.DoubleSide }); if (n.startsWith('gy')) o.material.name = n; return; }
      const m = new THREE.MeshStandardMaterial({ ...p, lightMap: lum, lightMapIntensity: Math.PI * info.echelle });
      if (TUILES[type]) { m.map = tuile(type); m.normalMap = tuile(type, true); m.normalScale.setScalar(TUILES[type][1]); m.color.multiplyScalar(1.12); }
      if (type === 'verre') { m.transparent = true; m.opacity = s.opacity; m.depthWrite = false; }
      if (type === 'asphalte') m.roughness = .5; m.envMapIntensity = m.roughness < .55 ? .55 : .12; if (m.metalness > .5) { m.metalness = .55; m.envMapIntensity = .8; }
      o.material = fige(m); refl.push(m);
    });
    groupe.add(g.scene);
    // une « photo » à 360° du lieu éclaire les personnages et sert de reflet
    const sc = new THREE.Scene(); sc.background = new THREE.Color(AMBIANCE[nom].fond); sc.add(groupe); const [ax, ay] = info.arene; const cube = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }), cam = new THREE.CubeCamera(.1, 60, cube); cam.position.set(ax, 1.5, -ay); cam.update(this.rendu, sc); const env = this.pmrem.fromCubemap(cube.texture).texture; for (const m of refl) { m.envMap = env; m.needsUpdate = true; } sc.remove(groupe);
    for (const [x, y, z, c, i, d] of info.lumieres) if (d) { const l = new THREE.PointLight(new THREE.Color(...c), i * 1.1, d, 1.8); l.position.set(x, z, -y); groupe.add(l); }
    let gyro = null; if (info.gyro) { const [x, y, z] = info.gyro; gyro = [['#ff2010', -1.2], ['#2050ff', 1.2]].map(([c, dx]) => { const l = new THREE.PointLight(c, 0, 16, 1.4); l.position.set(x + dx, z + .6, -y + 1.6); groupe.add(l); return l; }); }
    return { groupe, info, env, gyro };
  }
  maj(t, p) {
    const c = this.amb.cle; this.cle.target.position.copy(p); this.cle.position.set(p.x + c[0], p.y + c[1] + 1.5, p.z + c[2]);
    if (this.gyro) { const k = Math.sin(t * 7); this.gyro[0].intensity = Math.max(0, k) * 30; this.gyro[1].intensity = Math.max(0, -k) * 36; }
  }
  /* Repousse un cercle hors des obstacles */
  collision(p, r = .27) {
    for (let n = 0; n < 2; n++) for (const [x, y, sx, sy, rz] of this.info.collisions) {
      const dx = p.x - x, dz = p.z + y, c = Math.cos(rz), s = Math.sin(rz); const a = dx * c + (-dz) * s, b = -dx * s + (-dz) * c, hx = sx / 2, hy = sy / 2, qx = THREE.MathUtils.clamp(a, -hx, hx), qy = THREE.MathUtils.clamp(b, -hy, hy); let ex = a - qx, ey = b - qy, d = Math.hypot(ex, ey);
      if (d >= r) continue; if (d < 1e-5) { const ox = hx - Math.abs(a), oy = hy - Math.abs(b); if (ox < oy) { ex = Math.sign(a) || 1; ey = 0; d = -ox; } else { ex = 0; ey = Math.sign(b) || 1; d = -oy; } const k = r - d; p.x += (ex * c - ey * s) * k; p.z -= (ex * s + ey * c) * k; continue; }
      const k = (r - d) / d; p.x += (ex * c - ey * s) * k; p.z -= (ex * s + ey * c) * k;
    }
    return p;
  }
  bouche(x, y, z, marge = .16) {            // ce point est-il dans un mur ou un meuble haut ?
    const ici = this.pieces.some(([a, b, c, d, h]) => x > a && x < b && z > c && z < d && y < h) || (this.nom === 'commissariat' && x > 4.7 && x < 5.3 && z > -1.4 && z < .1 && y < 2.1); if (!ici) return true;
    for (const [cx, cy, sx, sy, rz, h] of this.info.collisions) { if (h < y) continue; const dx = x - cx, dy = -z - cy, c = Math.cos(rz), s = Math.sin(rz); if (Math.abs(dx * c + dy * s) < sx / 2 + marge && Math.abs(-dx * s + dy * c) < sy / 2 + marge) return true; }
    return false;
  }
  point(a) { return new THREE.Vector3(a[0], 0, -a[1]); }
}
