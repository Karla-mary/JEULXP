/* PERSONNAGE.JS : charge un personnage 3D et l'anime.
   Les animations sont calculées : chaque « pose » est une liste d'angles (en
   degrés) pour les os. Axes : x = pencher (+ vers l'avant), y = tourner, z = côté. */
import * as THREE from 'three';
import { GLTFLoader } from '../lib/loaders/GLTFLoader.js';
import { clone } from '../lib/utils/SkeletonUtils.js';

const chargeur = new GLTFLoader(), cache = {};
export function precharger(nom) {
  return cache[nom] ??= chargeur.loadAsync(`modeles/${nom}.glb`).then(g => {
    g.scene.traverse(o => {
      if (!o.isMesh) return;
      o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false;
      const m = o.material; m.side = THREE.DoubleSide; m.shadowSide = THREE.DoubleSide; m.metalness = 0; if (m.map) m.map.anisotropy = 8;
    });
    return g.scene;
  });
}
const D = Math.PI / 180, sin = Math.sin, cos = Math.cos, lerp = THREE.MathUtils.lerp, borne = THREE.MathUtils.clamp;
const bruit = (t, g) => sin(t * 1.3 + g) * .5 + sin(t * 2.17 + g * 2.3) * .3 + sin(t * 3.71 + g * 4.1) * .2;

/* ---- Les poses ---- */
const repos = t => ({
  bras_L: [2, 0, -29], bras_R: [2, 0, 29], avantbras_L: [16, 0, 0], avantbras_R: [16, 0, 0], doigts_L: [18, 0, 0], doigts_R: [18, 0, 0],
  torse: [1 + 1.2 * sin(t * 1.5), 0, 0], clavicule_L: [0, 0, .8 * sin(t * 1.5)], clavicule_R: [0, 0, -.8 * sin(t * 1.5)], cuisse_L: [-1, 4, -4.5], cuisse_R: [-1, -4, 4.5], pied_L: [0, 0, 3], pied_R: [0, 0, -3], tibia_L: [3, 0, 0], tibia_R: [3, 0, 0],
  dos: [0, 2 * bruit(t * .3, 1), 0], tete: [1.5 * bruit(t * .5, 2), 5 * bruit(t * .35, 5), 0],
});
function foulee(phi, a, course) {           // marche ou course : a = amplitude des jambes
  const s = sin(phi), g = x => Math.max(0, cos(x)) ** 1.4, f = course ? 78 : 46;
  return {
    cuisse_L: [-a * s - (course ? 8 : 2), 0, -5.5], cuisse_R: [a * s - (course ? 8 : 2), 0, 5.5], tibia_L: [(course ? 16 : 6) + f * g(phi + .35), 0, 0], tibia_R: [(course ? 16 : 6) + f * g(phi + Math.PI + .35), 0, 0],
    pied_L: [-8 * Math.max(0, s) + 16 * Math.max(0, -s - .2), 0, 0], pied_R: [-8 * Math.max(0, -s) + 16 * Math.max(0, s - .2), 0, 0],
    bras_L: [a * .85 * s, 0, -29], bras_R: [-a * .85 * s, 0, 29], avantbras_L: [course ? -42 : 8 - 10 * Math.max(0, -s), 0, 0], avantbras_R: [course ? -42 : 8 - 10 * Math.max(0, s), 0, 0],
    bassin: [course ? 7 : 2, 5 * s, 0], dos: [course ? 5 : 1, -5 * s, 0], torse: [course ? 3 : 1, -5 * s, 0], tete: [course ? -8 : -1, 4 * s, 0], doigts_L: [course ? 70 : 22, 0, 0], doigts_R: [course ? 70 : 22, 0, 0],
  };
}
const POSES = {
  repos, calme: repos,
  parle: t => ({ ...repos(t), bras_L: [-12 + 6 * bruit(t, 1), 0, -24], bras_R: [-18 + 10 * bruit(t * 1.2, 3), 0, 22], avantbras_L: [-18 + 14 * bruit(t * 1.1, 7), -14, 0], avantbras_R: [-38 + 22 * bruit(t * 1.4, 9), 16 + 10 * bruit(t, 2), 0], tete: [3 * bruit(t * 1.6, 2), 6 * bruit(t * .8, 5), 2 * bruit(t, 4)] }),
  nerveux: t => ({ ...repos(t), bras_L: [-16, 0, -20], avantbras_L: [-48 + 4 * bruit(t * 3, 1), -52, 0], bras_R: [-16, 0, 20], avantbras_R: [-44 + 4 * bruit(t * 3, 4), 50, 0], tete: [8, 16 * bruit(t * .9, 5), 0], torse: [5, 5 * bruit(t * .7, 3), 0], bassin: [0, 0, 1.6 * bruit(t * .8, 8)] }),
  en_colere: t => ({ ...repos(t), bras_R: [-42 + 12 * bruit(t * 2.2, 3), 0, 20], avantbras_R: [-34 + 20 * bruit(t * 2.2, 9), 8, 0], bras_L: [10, 0, -22], avantbras_L: [-14, -18, 0], torse: [8, 4 * bruit(t, 2), 0], tete: [2 + 4 * bruit(t * 2.5, 2), 0, 0] }),
  triste: t => ({ ...repos(t), torse: [9 + sin(t * 1.2), 0, 0], cou: [9, 0, 0], tete: [13, 5 * bruit(t * .4, 5), 2], bras_L: [-4, 0, -27], bras_R: [-4, 0, 27] }),
  moqueur: t => ({ ...repos(t), bras_L: [-30, 0, -22], avantbras_L: [-38, -78, 0], bras_R: [-28, 0, 22], avantbras_R: [-30, 76, 0], tete: [-5, 4 * bruit(t * .6, 5), 5], torse: [-3 + sin(t * 1.5), 0, 0], bassin: [0, 0, 2] }),
  chercher: t => ({ ...repos(t), dos: [26, 0, 0], torse: [16, 6 * sin(t * 1.7), 0], cou: [-4, 0, 0], tete: [4, 12 * sin(t * 1.3), 0], bras_L: [-34 + 10 * sin(t * 3.1), 0, -22], bras_R: [-40 + 10 * sin(t * 2.6 + 2), 0, 22], avantbras_L: [-14 + 14 * sin(t * 2.4), -12, 0], avantbras_R: [-12 + 14 * sin(t * 2.9 + 1), 12, 0], tibia_L: [16, 0, 0], tibia_R: [16, 0, 0], cuisse_L: [-16, 6, 3], cuisse_R: [-12, -6, -3] }),
  accroupi: t => ({ ...repos(t), cuisse_L: [-104, 14, 0], tibia_L: [112, 0, 0], pied_L: [-8, 0, 0], cuisse_R: [-58, -12, 0], tibia_R: [122, 0, 0], pied_R: [34, 0, 0], dos: [22, 0, 0], torse: [14, 5 * sin(t * 1.6), 0], tete: [8, 10 * sin(t * 1.2), 0], bras_L: [-30, 0, -20], bras_R: [-52 + 8 * sin(t * 2.6), 0, 20], avantbras_L: [-20, -20, 0], avantbras_R: [2 + 12 * sin(t * 2.9), 10, 0] }),
  reflechir: t => ({ ...repos(t), bras_L: [-26, 0, -20], avantbras_L: [-40, -70, 0], bras_R: [-44, 0, 18], avantbras_R: [-88, 92, 0], doigts_R: [40, 0, 0], tete: [7, 5 * bruit(t * .5, 5), 0] }),
  telephoner: t => ({ ...repos(t), bras_R: [-46, 0, 24], avantbras_R: [-104, 104, 0], doigts_R: [40, 0, 0], tete: [4, -6 + 5 * bruit(t * .5, 5), -5] }),
  attendre: t => POSES.moqueur(t),
  assis: t => ({ ...repos(t), cuisse_L: [-86, 5, 0], cuisse_R: [-86, -5, 0], tibia_L: [84, 0, 0], tibia_R: [84, 0, 0], dos: [4, 0, 0], torse: [8 + sin(t * 1.4), 0, 0], bras_L: [-32, 0, -20], bras_R: [-32, 0, 20], avantbras_L: [-30, -30, 0], avantbras_R: [-30, 30, 0], tete: [2, 5 * bruit(t * .4, 5), 0] }),
  menotte: t => ({ ...repos(t), bras_L: [26, 0, -30], bras_R: [26, 0, 30], avantbras_L: [52, -34, 0], avantbras_R: [52, 34, 0], cou: [8, 0, 0], tete: [10, 0, 0], torse: [8, 0, 0] }),
  garde: t => ({ ...repos(t), dos: [8, 14, 0], torse: [6, 6, 0], cuisse_L: [-24, 4, 3], tibia_L: [26, 0, 0], cuisse_R: [8, -10, -4], tibia_R: [22, 0, 0], bras_L: [-46 + 3 * sin(t * 5), 0, -20], avantbras_L: [-72, -14, 0], bras_R: [-34 + 3 * sin(t * 5 + 1), 0, 22], avantbras_R: [-84, 18, 0], doigts_L: [82, 0, 0], doigts_R: [82, 0, 0], pouce_L: [40, -20, 0], pouce_R: [40, 20, 0], tete: [0, -16, 0] }),
};
/* ---- Gestes courts, joués par-dessus la pose (p va de 0 à 1) ---- */
const GESTES = {
  poing: p => { const k = p < .35 ? p / .35 : 1 - (p - .35) / .65; return { bras_R: [-34 - 56 * k, 0, 22 - 14 * k], avantbras_R: [-84 + 106 * k, 18 - 18 * k, 0], dos: [8 + 4 * k, 14 + 22 * k, 0], torse: [6, 6 + 22 * k, 0], tete: [0, -16 - 30 * k, 0] }; },
  elan: p => { const k = sin(Math.min(1, p * 1.2) * Math.PI / 2); return { bras_R: [14 * k, 0, 40], avantbras_R: [-96, 10, 0], dos: [2, -24 * k, 0], torse: [0, -20 * k, 0] }; },
  touche: p => { const k = sin(p * Math.PI); return { dos: [-16 * k, 10 * k, 0], torse: [-14 * k, 8 * k, 0], tete: [-18 * k, 20 * k, 0] }; },
  esquive: p => { const k = sin(p * Math.PI); return { bassin: [0, 0, 0], dos: [26 * k, 0, 0], torse: [18 * k, 0, 0], cuisse_L: [-50 * k, 0, 0], tibia_L: [60 * k, 0, 0], cuisse_R: [-34 * k, 0, 0], tibia_R: [64 * k, 0, 0] }; },
  ramasser: p => { const k = sin(p * Math.PI); return { bras_R: [-60 * k, 0, 24], avantbras_R: [-30 * k, 10, 0], tete: [12 * k, 0, 0] }; },
};
const HUMEURS = { calme: {}, nerveux: { triste: .5 }, en_colere: { colere: .95 }, triste: { triste: 1 }, moqueur: { sourire: .7 } };

const _q = new THREE.Quaternion(), _e = new THREE.Euler(), _v = new THREE.Vector3(), _w = new THREE.Vector3();
export class Personnage {
  static async creer(nom) { const modele = await precharger(nom); return new Personnage(nom, clone(modele)); }
  constructor(nom, modele) {
    this.nom = nom; this.objet = new THREE.Group(); this.corps = new THREE.Group(); this.objet.add(this.corps); this.corps.add(modele);
    this.os = {}; this.angles = {}; this.t = Math.random() * 20; this.phi = 0; this.vitesse = 0; this.pose = 'repos'; this.geste = null; this.chute = 0; this.cible = null; this.parole = 0; this.humeur = 'calme'; this.clin = 2; this.regardY = 0; this.regardX = 0;
    this.maillages = [];
    modele.updateMatrixWorld(true);
    modele.traverse(o => {
      if (o.isSkinnedMesh) { this.maillages.push(o); }
      if (o.isBone) { const monde = new THREE.Quaternion(); o.getWorldQuaternion(monde); this.os[o.name] = { o, local: o.quaternion.clone(), monde, inverse: monde.clone().invert() }; this.angles[o.name] = [0, 0, 0]; }
    });
    this.bassinY = this.os.bassin.o.position.clone(); this.pieds = ['pied_L', 'pied_R'].map(n => this.os[n].o); this.hautPied = this.pieds[0].getWorldPosition(_v).y; this.hTete = this.os.tete.o.getWorldPosition(_v).y + .12;
    this.morphes = this.maillages[0]?.morphTargetDictionary ?? {}; this.influences = this.maillages.map(m => m.morphTargetInfluences).filter(Boolean); this.visage = {};
  }
  get position() { return this.objet.position; }
  get cap() { return this.objet.rotation.y; } set cap(v) { this.objet.rotation.y = v; }
  tete(v = new THREE.Vector3()) { return this.os.tete.o.getWorldPosition(v).add(_w.set(0, .09, 0)); }
  tournerVers(p, dt = 1, vit = 9) { const a = Math.atan2(p.x - this.position.x, p.z - this.position.z); let d = a - this.cap; d = Math.atan2(sin(d), cos(d)); this.cap += d * Math.min(1, dt * vit); return Math.abs(d); }
  jouer(nom, duree = .6) { this.geste = { nom, t: 0, duree }; }
  morphe(nom, v) { const i = this.morphes[nom]; if (i !== undefined) for (const l of this.influences) l[i] = v; }
  maj(dt) {
    this.t += dt; const v = this.vitesse;
    let pose = (POSES[this.pose] ?? repos)(this.t);
    if (v > .08) {
      const course = borne((v - 2.2) / 1.6, 0, 1); this.phi += dt * Math.PI * 2 * v / lerp(1.45, 2.75, course);
      const marche = foulee(this.phi, lerp(13 + 11 * Math.min(1, v / 1.5), 43, course), course > .5), k = borne(v / .7, 0, 1); pose = { ...pose };
      for (const n in marche) { const garder = this.pose === 'menotte' && /bras/.test(n); if (!garder) pose[n] = (pose[n] ?? [0, 0, 0]).map((a, i) => lerp(a, marche[n][i], k)); }
    }
    let raideur = 11;
    if (this.geste) { const g = this.geste; g.t += dt; const p = g.t / g.duree; if (p >= 1) this.geste = null; else { pose = { ...pose, ...GESTES[g.nom](p) }; raideur = 26; } }
    if (v > 2) raideur = 18;
    const k = 1 - Math.exp(-dt * raideur);
    // le regard suit une cible
    let ry = 0, rx = 0;
    if (this.cible) { const c = this.cible.isVector3 ? this.cible : this.cible.tete(_v); const h = this.hTete + this.position.y, dx = c.x - this.position.x, dz = c.z - this.position.z; let a = Math.atan2(dx, dz) - this.cap; a = Math.atan2(sin(a), cos(a)); if (Math.abs(a) < 1.9) { ry = borne(a / D, -62, 62); rx = borne(-Math.atan2(c.y - h, Math.hypot(dx, dz)) / D, -25, 25); } }
    this.regardY += (ry - this.regardY) * Math.min(1, dt * 5); this.regardX += (rx - this.regardX) * Math.min(1, dt * 5);
    for (const n in this.os) {
      const a = this.angles[n], b = pose[n] ?? [0, 0, 0], os = this.os[n]; for (let i = 0; i < 3; i++) a[i] += (b[i] - a[i]) * k;
      let [x, y, z] = a; if (n === 'cou') { y += this.regardY * .4; x += this.regardX * .4; } if (n === 'tete') { y += this.regardY * .55; x += this.regardX * .6 + (this.parole > 0 ? 2.5 * bruit(this.t * 5, 3) : 0); }
      _q.setFromEuler(_e.set(x * D, y * D, z * D, 'YXZ')); os.o.quaternion.copy(os.local).multiply(os.inverse).multiply(_q).multiply(os.monde);
    }
    // les pieds restent au sol, quelle que soit la pose
    const bassin = this.os.bassin.o; bassin.position.copy(this.bassinY); this.corps.position.y = 0; this.corps.rotation.x = 0;
    this.corps.updateMatrixWorld(true); const bas = Math.min(...this.pieds.map(p => p.getWorldPosition(_v).y)) - this.position.y - this.hautPied;
    const rebond = v > 2.4 ? .05 * Math.abs(sin(this.phi)) : 0; this.corps.position.y = -bas + rebond;
    if (this.chute > 0) { this.corps.rotation.x = -this.chute * 1.5; this.corps.position.y = -bas * (1 - this.chute) + .12 * this.chute; }
    // visage : clignement, parole, humeur
    this.clin -= dt; if (this.clin < -.14) this.clin = 1.5 + Math.random() * 4; this.morphe('clin', this.chute > .5 ? 1 : this.clin < 0 ? sin(-this.clin / .14 * Math.PI) : 0);
    this.parole = Math.max(0, this.parole - dt); const bouche = this.parole > 0 && this.volume ? this.volume() * .8 : this.parole > 0 ? borne(.28 + .5 * bruit(this.t * 11, 1) + .3 * bruit(this.t * 17, 4), 0, .85) : 0; const h = HUMEURS[this.humeur] ?? {};
    for (const [n, c] of [['bouche', bouche], ['sourire', h.sourire ?? 0], ['colere', h.colere ?? 0], ['triste', h.triste ?? 0]]) { this.visage[n] = lerp(this.visage[n] ?? 0, c, Math.min(1, dt * (n === 'bouche' ? 18 : 4))); this.morphe(n, this.visage[n]); }
  }
}
