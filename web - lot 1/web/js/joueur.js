/* JOUEUR.JS : clavier, souris, manette, déplacement et caméra à la troisième personne. */
import * as THREE from 'three';
import * as sons from './sons.js';
const borne = THREE.MathUtils.clamp;
export class Commandes {
  constructor(toile) {
    this.touches = new Set(); this.dx = this.dy = 0; this.ecoute = () => {}; this.actif = () => false; this.manette = {};
    addEventListener('keydown', e => { const champ = /INPUT|SELECT/.test(e.target.tagName); if (e.code === 'Tab' && this.actif() || (e.code === 'Space' && !champ && e.target === document.body)) e.preventDefault(); if (e.repeat) return; if (!champ) this.touches.add(e.code); this.ecoute(e.code, champ, e); });
    addEventListener('keyup', e => this.touches.delete(e.code)); addEventListener('blur', () => this.touches.clear());
    toile.addEventListener('mousedown', e => { if (!this.actif()) return; if (document.pointerLockElement !== toile) { toile.requestPointerLock?.()?.catch?.(() => {}); this.glisse = true; } if (e.button === 0) this.ecoute('Clic'); }); addEventListener('mouseup', () => this.glisse = false);
    addEventListener('mousemove', e => { if (document.pointerLockElement === toile || this.glisse) { this.dx += borne(e.movementX, -120, 120); this.dy += borne(e.movementY, -120, 120); } }); this.toile = toile;
  }
  verrouiller() { if (this.actif()) this.toile.requestPointerLock?.()?.catch?.(() => {}); }
  direction() { const t = this.touches, a = (p, m) => (t.has(p) ? 1 : 0) - (t.has(m) ? 1 : 0); let x = a('KeyD', 'KeyA'), y = a('KeyW', 'KeyS') + a('ArrowUp', 'ArrowDown'); const g = this.lireManette(); x += g.x; y -= g.y; const l = Math.hypot(x, y); return l > 1 ? [x / l, y / l] : [x, y]; }
  get course() { return this.touches.has('ShiftLeft') || this.touches.has('ShiftRight') || this.manette.course; }
  lireManette() { const p = [...(navigator.getGamepads?.() ?? [])].find(Boolean), z = v => Math.abs(v) < .18 ? 0 : v; if (!p) return { x: 0, y: 0 }; const b = i => p.buttons[i]?.pressed; const carte = { 0: 'KeyE', 1: 'Space', 2: 'Clic', 3: 'KeyF', 8: 'Tab', 9: 'Escape', 14: 'Digit1', 12: 'Digit2', 15: 'Digit3' }; for (const i in carte) { if (b(i) && !this.manette[i]) this.ecoute(carte[i], false); this.manette[i] = b(i); } this.manette.course = b(7) || b(10); this.dx += z(p.axes[2] ?? 0) * 16; this.dy += z(p.axes[3] ?? 0) * 10; return { x: z(p.axes[0]), y: z(p.axes[1]) }; }
}
export class Camera {
  constructor(cam) { this.cam = cam; this.yaw = 0; this.pitch = .16; this.dist = 2.7; this.d = 2.7; this.focal = 52; this.inverse = false; this.cote = .42; this.secousse = 0; this.t = 0; this.pos = new THREE.Vector3(); this.vise = new THREE.Vector3(); this.plan = null; }
  suivre(dt, monde, perso, cmd, cible) {
    this.yaw -= cmd.dx * .0026; this.pitch = borne(this.pitch + cmd.dy * .0022 * (this.inverse ? -1 : 1), -.45, .95); cmd.dx = cmd.dy = 0; const fl = (cmd.touches.has('ArrowLeft') ? 1 : 0) - (cmd.touches.has('ArrowRight') ? 1 : 0); this.yaw += fl * dt * 2.2;
    if (cible) { const a = Math.atan2(cible.x - perso.position.x, cible.z - perso.position.z) + .35; let d = a - this.yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); this.yaw += d * Math.min(1, dt * 2.5); }
    const cp = Math.cos(this.pitch), av = new THREE.Vector3(Math.sin(this.yaw) * cp, -Math.sin(this.pitch), Math.cos(this.yaw) * cp), dr = new THREE.Vector3(-Math.cos(this.yaw), 0, Math.sin(this.yaw)); const p = perso.position, pivot = new THREE.Vector3(p.x, p.y + 1.52, p.z);
    let c = this.cote; while (c > .05 && monde.bouche(pivot.x + dr.x * c, pivot.y, pivot.z + dr.z * c, .12)) c -= .08; pivot.addScaledVector(dr, Math.max(0, c)); let d = .35; const max = this.dist; while (d < max && !monde.bouche(pivot.x - av.x * (d + .12), pivot.y - av.y * (d + .12), pivot.z - av.z * (d + .12), .1)) d += .08; d = Math.min(d, max);
    this.d += (d - this.d) * (d < this.d ? 1 - Math.exp(-dt * 22) : 1 - Math.exp(-dt * 3)); this.pos.copy(pivot).addScaledVector(av, -this.d); this.pos.y = Math.max(.22, this.pos.y); this.vise.copy(pivot).add(av); this.poser(dt, 1); return av;
  }
  /* Plan fixe : position, point visé, focale. Avec un léger tremblé de caméra portée. */
  cadrer(pos, vise, focal, dt, douceur = 1) { this.pos.lerp(pos, douceur); this.vise.lerp(vise, douceur); this.focal += (focal - this.focal) * Math.min(1, dt * 3); this.poser(dt, 1.6); }
  poser(dt, trem) { this.t += dt; const t = this.t, s = this.secousse; this.secousse = Math.max(0, s - dt * 2.4); const k = .004 * trem + s * .05; this.cam.position.set(this.pos.x + k * Math.sin(t * 1.1), this.pos.y + k * Math.sin(t * 1.7 + 2) + s * .03 * Math.sin(t * 60), this.pos.z + k * Math.sin(t * 1.3 + 4)); this.cam.lookAt(this.vise.x + k * Math.sin(t * .9 + 1), this.vise.y + k * Math.sin(t * 1.2), this.vise.z); if (Math.abs(this.cam.fov - this.focal) > .05) { this.cam.fov = this.focal; this.cam.updateProjectionMatrix(); } }
}
/* Déplace le personnage du joueur selon les touches. */
export function deplacer(dt, perso, cmd, camera, monde, obstacles, { vitesse = 1, regard } = {}) {
  const [x, y] = cmd.direction(), n = Math.hypot(x, y), but = n > .1 ? (cmd.course ? 4.3 : 1.75) * vitesse * Math.min(1, n + .2) : 0; perso.vitesse += (but - perso.vitesse) * Math.min(1, dt * (but ? 8 : 12)); if (perso.vitesse < .03) perso.vitesse = 0;
  if (n > .1) { const a = camera.yaw + Math.atan2(-x, y); let d = a - perso.cap; d = Math.atan2(Math.sin(d), Math.cos(d)); if (!regard) perso.cap += d * Math.min(1, dt * 11); perso.direction = a; }
  if (regard) perso.tournerVers(regard, dt, 12); if (perso.vitesse) avancer(perso, regard ? perso.direction : perso.cap, perso.vitesse * dt, monde, obstacles);
  perso.foulee = (perso.foulee ?? 0) + perso.vitesse * dt; if (perso.foulee > (perso.vitesse > 2.4 ? 1.35 : .74)) { perso.foulee = 0; sons.pas(perso.vitesse > 2.4); }
}
export function avancer(perso, cap, d, monde, obstacles = []) { const p = perso.position, n = Math.ceil(d / .12); for (let i = 0; i < n; i++) { p.x += Math.sin(cap) * d / n; p.z += Math.cos(cap) * d / n; for (const o of obstacles) { if (o === perso) continue; const dx = p.x - o.position.x, dz = p.z - o.position.z, l = Math.hypot(dx, dz), r = .55; if (l < r && l > 1e-4) { p.x += dx / l * (r - l); p.z += dz / l * (r - l); } } monde.collision(p); } }
