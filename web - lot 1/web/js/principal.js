/* PRINCIPAL.JS : le chef d'orchestre du jeu 3D. */
import * as THREE from 'three';
import { Monde } from './monde.js';
import { Personnage, precharger } from './personnage.js';
import { Commandes, Camera, deplacer, avancer } from './joueur.js';
import { $, api, avis, sousTitre, noir, carton } from './interface.js';
import * as ui from './interface.js';
import * as sons from './sons.js';
import { utiliserReflets } from './objets.js';
import { accueil } from './accueil.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z), attendre = s => new Promise(r => setTimeout(r, s * 1000)), borne = THREE.MathUtils.clamp;
const rendu = new THREE.WebGLRenderer({ canvas: $('vue'), antialias: true, powerPreference: 'high-performance' });
rendu.setPixelRatio(Math.min(devicePixelRatio, 1.5)); rendu.toneMapping = THREE.AgXToneMapping; rendu.toneMappingExposure = 1.4; rendu.shadowMap.enabled = true; rendu.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(), cam3 = new THREE.PerspectiveCamera(52, 1, .05, 90), monde = new Monde(rendu, scene), cmd = new Commandes($('vue')), camera = new Camera(cam3);
const dim = () => { rendu.setSize(innerWidth, innerHeight, false); cam3.aspect = innerWidth / innerHeight; cam3.updateProjectionMatrix(); }; addEventListener('resize', dim); dim();
const options = { son: true, voix: true, inverse: false, appliquer() { sons.volume(this.son ? .55 : 0); sons.activerVoix(this.voix); camera.inverse = this.inverse; try { localStorage.setItem('brigade-options-2', JSON.stringify({ son: this.son, voix: this.voix, inverse: this.inverse })); } catch { } } };
try { Object.assign(options, JSON.parse(localStorage.getItem('brigade-options-2') ?? '{}')); } catch { }

let mode = 'menu', etat = null, infos = null, heros = null, pnj = {}, pres = null, suivi = null, instinct = 0, conv = null, plan = null, combat = null, occupe = false, passer = null;
const jeu = window.jeu = { get mode() { return mode; }, get etat() { return etat; }, get heros() { return heros; }, get pnj() { return pnj; }, monde, camera, cmd, get pres() { return pres; }, get combat() { return combat; } };
cmd.actif = () => mode === 'jeu' || mode === 'combat';
const TOUCHES = [['E', 'agir'], ['F', 'instinct'], ['T', 'action libre'], ['Tab', 'dossier'], ['Échap', 'pause']];

/* ==================== Personnages dans un lieu ==================== */
async function entrer(code, { ou } = {}) {
  const l = etat.lieux[code]; await monde.charger(l.decor); utiliserReflets(monde.scene.environment); for (const p of Object.values(pnj)) scene.remove(p.objet); pnj = {}; pres = null; const i = monde.info, centre = monde.point(i.arene);
  const ajouter = async (cle, modele, place, regarde = centre) => { const p = await Personnage.creer(modele); p.position.copy(monde.point(place)); p.tournerVers(regarde, 1, 99); p.cle = cle; scene.add(p.objet); pnj[cle] = p; p.maj(.5); return p; };
  await ajouter('policier', 'policier', i.policier); if (i.capitaine) await ajouter('capitaine', 'capitaine', i.capitaine);
  let n = 0; for (const [c, s] of Object.entries(etat.suspects)) if (s.lieu === code) { const p = i.chaise ? await ajouter(c, s.modele, i.chaise, monde.point(i.interro)) : await ajouter(c, s.modele, i.pnj[n++ % i.pnj.length]); p.pose = i.chaise ? 'assis' : poseDe(s); p.assis = !!i.chaise; p.humeur = s.attitude; }
  const e = ou ?? i.entree; heros.position.copy(monde.point(e)); heros.tournerVers(centre, 1, 99); camera.yaw = heros.cap; camera.pitch = .14; camera.d = 1.5; heros.vitesse = 0; heros.pose = 'repos'; heros.chute = 0; heros.maj(.5); sons.ambiance(l.decor); rendu.compile(scene, cam3);
}
const poseDe = s => ({ calme: 'calme', nerveux: 'nerveux', en_colere: 'en_colere', triste: 'triste', moqueur: 'moqueur' }[s.attitude] ?? 'calme');

/* ==================== Réponses du serveur ==================== */
async function agir(chemin, donnees) { occupe = true; try { const r = await api(chemin, donnees); if (r.etat) etat = r.etat; return r.scene; } catch (e) { avis(e.message, 'Problème', true); return null; } finally { occupe = false; } }
const hud = () => ui.majHud(etat, suivi);
function commenter(fait) { const f = etat; api('raconter', { fait }).then(r => { if (!r.etat || etat?.fin) return; if (r.etat.minutes === etat.minutes) etat.pistes = r.etat.pistes; etat.journal = r.etat.journal; hud(); if (r.scene.recit && mode === 'jeu') sousTitre(r.scene.recit); }).catch(() => { }); }
function reprendre() { ui.fermer(true); mode = 'jeu'; document.body.classList.remove('cine', 'face', 'lutte'); hud(); ui.touches(TOUCHES); cmd.verrouiller(); if (etat.fin) finir(); }

/* ==================== Points d'intérêt ==================== */
function interets() {
  const l = [], i = monde.info, ici = etat.lieux[etat.lieu], com = etat.lieu === 'commissariat';
  i.points.forEach((p, n) => { const base = { pos: monde.point([p.x, p.y]), vise: V(p.ax, p.h, -p.ay), cle: 'p' + n, n }; if (com) l.push({ ...base, texte: ['Consulter le tableau d\'enquête', 'Relire le journal', 'Envoyer un indice au laboratoire'][n], faire: () => { mode = 'panneau'; dossier(['suspects', 'journal', 'indices'][n]); } }); else if (!ici.fouilles.includes(n)) l.push({ ...base, guide: { type: 'fouiller', cible: n }, texte: `Fouiller ici : ${p.nom}`, faire: () => fouiller(n, p) }); });
  for (const [c, p] of Object.entries(pnj)) { const s = etat.suspects[c], base = { pos: p.position, vise: p.position.clone().setY(1.75), cle: c, perso: p, rayon: p.assis ? 2.7 : 1.9 }; if (s) l.push({ ...base, guide: { type: 'parler', cible: c }, texte: `Interroger ${s.nom}`, faire: () => parler(c) }); else if (c === 'capitaine') l.push({ ...base, texte: 'Accuser quelqu\'un auprès de la capitaine Delgado', faire: () => accuser() }); else l.push({ ...base, rayon: 1.5, discret: true, texte: 'Parler au policier', faire: () => policier() }); }
  l.push({ pos: monde.point(i.sortie), vise: monde.point(i.sortie).setY(1.3), cle: 'sortie', rayon: 1.5, guide: { type: 'aller' }, texte: 'Aller ailleurs', faire: () => { mode = 'panneau'; ui.carte(etat, aller); attendreFermeture(); } }); return l;
}
const attendreFermeture = () => { const o = new MutationObserver(() => { if ($('panneau').hidden) { o.disconnect(); if (mode === 'panneau') reprendre(); } }); o.observe($('panneau'), { attributes: true }); };
function dossier(onglet) { ui.dossier(etat, { analyser, convoquer, accuser: () => accuser() }, onglet); attendreFermeture(); }

async function fouiller(n, p) {
  mode = 'action'; const but = V(p.ax, p.h, -p.ay); heros.vitesse = 0; heros.cible = but; heros.pose = p.h < .55 ? 'accroupi' : 'chercher'; const t0 = performance.now(); let tourne = setInterval(() => heros.tournerVers(but, .016, 10), 16);
  const s = await agir('action/fouiller', { point: n }); await attendre(Math.max(0, 1.7 - .12 * etat.stats.observation - (performance.now() - t0) / 1000)); clearInterval(tourne); heros.pose = 'repos'; heros.cible = null; if (!s) return reprendre();
  if (suivi?.type === 'fouiller') suivi = null;
  if (s.trouvaille) { sons.indice(); mode = 'panneau'; await ui.trouvaille(s.trouvaille); hud(); } else avis(s.phrase.replace(/^Fouille \((.+?)\) : (.)/, (_, a, b) => `${a[0].toUpperCase() + a.slice(1)} : ${b}`)); reprendre();
}
async function analyser(code) { ui.fermer(true); mode = 'action'; heros.pose = 'telephoner'; const s = await agir('action/analyser', { indice: code }); await attendre(1.4); heros.pose = 'repos'; if (s) { sons.revelation(); avis(s.phrase, 'Laboratoire'); } reprendre(); }

/* ==================== Conversations ==================== */
async function parler(code) {
  const s = etat.suspects[code], p = pnj[code]; mode = 'dialogue'; document.exitPointerLock?.(); document.body.classList.add('face'); $('avis').replaceChildren(); heros.vitesse = 0; if (suivi?.type === 'parler') suivi = null; heros.cible = p; p.cible = heros;
  const d = V().subVectors(heros.position, p.position).setY(0).normalize(); if (!p.assis) { heros.position.copy(p.position).addScaledVector(d, 1.25); monde.collision(heros.position); } else heros.position.copy(monde.point(monde.info.interro)); plan = planDialogue(p); camera.focal = 34;
  conv = new ui.Conversation(s, { poser: q => demander(q), quitter, montrerIndice: () => { ui.choisirIndice(etat, (c, i) => { ui.fermer(true); demander(`Regardez cet objet : ${i.nom.toLowerCase()}.`, c); }); } }); const deja = s.dialogue.filter(r => r.qui === 'suspect').pop(); conv.ecrire(deja ? deja.texte : p.assis ? 'La personne attend, assise en face de vous.' : 'La personne vous observe et attend votre question.');
  async function demander(q, indice) {
    if (conv.occupe) return; conv.attendre(true, q); sousTitre(''); sons.clic(); heros.parole = .8; heros.pose = 'parle'; if (indice) heros.jouer('ramasser', .9); const r = await agir('action/parler', { suspect: code, message: q, indice: indice ?? null }); const son = r?.replique ? await sons.preparer(r.replique, s.modele) : null; heros.pose = 'repos'; if (!conv) return; conv.attendre(false); if (!r || !r.replique) { conv.ecrire(r?.phrase ?? 'Silence.'); return; }
    conv.ecrire(r.replique); conv.questions(r.questions); conv.tension(r.tension); p.humeur = r.attitude; if (!p.assis) p.pose = r.attitude === 'calme' ? 'parle' : r.attitude; const duree = sons.dire(r.replique, son, p, { femme: s.modele.startsWith('femme'), age: s.age }); if (r.attitude === 'en_colere') camera.secousse = .25;
    if (r.revelation) { sons.revelation(); plan.serre = true; avis(r.revelation.texte, r.revelation.type === 'alibi' ? 'Alibi noté dans le dossier' : 'Secret révélé'); } setTimeout(() => { if (conv && !p.assis && p.pose === 'parle') p.pose = 'calme'; }, duree * 1000); if (etat.fin) quitter();
  }
  function quitter() { sons.taire(); conv?.fermer(); conv = null; heros.cible = p.cible = null; heros.pose = 'repos'; if (!p.assis) p.pose = poseDe(etat.suspects[code]); camera.yaw = heros.cap; plan = null; camera.focal = 52; reprendre(); }
  jeu.quitterDialogue = quitter;
}
function planDialogue(p) {                  // gros plan sur le suspect, par-dessus l'épaule du joueur
  const tete = p.tete(), j = heros.tete(), d = V().subVectors(j, tete).setY(0).normalize(), c = V(d.z, 0, -d.x); for (const s of [1, -1]) for (const r of [1.55, 1.2, .95]) { const q = tete.clone().addScaledVector(d, r).addScaledVector(c, s * .62); q.y = tete.y + .03; if (!monde.bouche(q.x, q.y, q.z, .1)) return { perso: p, pos: q, cote: c.clone().multiplyScalar(-s * .16) }; } return { perso: p, pos: tete.clone().addScaledVector(d, .9), cote: V() };
}
function policier() { const l = [`Personne n'est entré depuis notre arrivée, ${etat.joueur.split(' ')[0]}.`, 'Les repères jaunes montrent où fouiller.', `La victime, c'est ${etat.victime.nom}. ${etat.victime.description}`, 'Si un suspect ne parle pas, montrez-lui un indice.', 'Au commissariat, les suspects craquent plus vite.']; const p = pnj.policier; p.cible = heros; p.pose = 'parle'; const t = l[(policier.n = (policier.n ?? -1) + 1) % l.length]; sons.preparer(t, 'policier').then(son => { sousTitre(t, 'Policier en faction'); const d = sons.dire(t, son, p, { age: 34 }); setTimeout(() => { p.cible = null; p.pose = 'repos'; }, d * 1000 + 600); }); }

/* ==================== Déplacements entre les lieux ==================== */
async function aller(code) { ui.fermer(true); mode = 'action'; const s = await agir('action/aller', { lieu: code }); if (!s) return reprendre(); if (!s.arrive) { avis(s.phrase); return reprendre(); } await voyage(code); commenter(s.fait); if (etat.combat) return lancerCombat('agresseur'); reprendre(); }
async function convoquer(code) { ui.fermer(true); mode = 'action'; heros.pose = 'telephoner'; const s = await agir('action/convoquer', { suspect: code }); if (!s) return reprendre(); await attendre(1); await voyage('commissariat'); avis(s.phrase); suivi = { type: 'parler', cible: code }; reprendre(); }
async function voyage(code) { suivi = null; sons.porte(); await noir(1); carton(etat.lieux[code].nom, `${etat.quartier[0].toUpperCase() + etat.quartier.slice(1)}, ${etat.heure}`); const t = performance.now(); await entrer(code); await attendre(Math.max(0, 1.7 - (performance.now() - t) / 1000)); carton(); noir(0); }
async function libre(texte) {
  ui.fermer(true); mode = 'action'; heros.pose = 'reflechir'; const s = await agir('action/libre', { texte }); heros.pose = 'repos'; if (!s) return reprendre(); if (s.refus) { avis(s.refus, 'Impossible'); return reprendre(); }
  if (s.guide) { const g = s.guide; if (g.type === 'accuser') { mode = 'jeu'; return accuser(g.cible); } if (g.type === 'analyser') { mode = 'panneau'; return dossier('indices'); } suivre(g); return reprendre(); }
  const g = { chercher: 'chercher', reflechir: 'reflechir', parler: 'parle', frapper: 'garde', telephoner: 'telephoner', attendre: 'attendre' }[s.geste] ?? 'reflechir'; heros.pose = g; if (s.geste === 'frapper') heros.jouer('poing', .6); sousTitre(s.recit); if (s.jet) avis(`Dé ${s.jet.de} + ${s.jet.stat}${s.jet.avantage ? ' + ' + s.jet.avantage : ''} = ${s.jet.total}, il fallait ${s.jet.seuil}.`, `${s.jet.caracteristique} : ${{ reussite: 'réussite', partielle: 'réussite partielle', echec: 'raté' }[s.jet.resultat]}`); await attendre(2.6); heros.pose = 'repos'; reprendre();
}
function suivre(g) {
  if (g.type === 'convoquer') return convoquer(g.cible); if (g.type === 'analyser') { mode = 'panneau'; return dossier('indices'); } if (g.type === 'accuser') return accuser(g.cible);
  if (g.type === 'parler' && g.cible && !pnj[g.cible]) { const s = etat.suspects[g.cible]; avis(`${s.nom} se trouve ici : ${etat.lieux[s.lieu].nom}. Allez vers la sortie.`); suivi = { type: 'aller', cible: s.lieu }; } else suivi = g; sons.clic(); hud();
}

/* ==================== Combat en temps réel ==================== */
async function lancerCombat(qui) {
  const suspect = etat.suspects[qui], modele = suspect ? suspect.modele : 'agresseur'; let p = pnj[qui]; if (!p) { p = await Personnage.creer(modele); scene.add(p.objet); pnj[qui] = p; p.position.copy(monde.point(monde.info.arene)); const a = monde.point(monde.info.sortie); p.position.lerp(a, suspect ? .1 : .25); monde.collision(p.position); if (p.position.distanceTo(heros.position) < 2) { p.position.copy(heros.position).addScaledVector(V(Math.sin(heros.cap), 0, Math.cos(heros.cap)), 2.4); monde.collision(p.position); } }
  p.assis = false; p.pose = 'garde'; p.humeur = 'en_colere'; heros.pose = 'garde'; p.maj(.1); sons.alarme(); document.body.classList.remove('cine', 'face'); document.body.classList.add('lutte'); hud(); ui.touches([['Clic', 'frapper'], ['Espace', 'esquiver']]); const nom = suspect?.nom ?? 'Agresseur masqué'; avis(suspect ? `${nom} refuse de se laisser arrêter. Maîtrisez-le !` : 'Un inconnu masqué vous attaque !', 'Défendez-vous', true);
  combat = { p, nom, qui, pv: etat.combat.pv, max: etat.combat.pv, force: etat.combat.force, degats: etat.combat.degats, vie: etat.pv, etat: 'approche', t: 1.1, invincible: 0, recharge: 0 }; $('ennemi').hidden = false; $('ennemi').firstElementChild.textContent = nom; mode = 'combat'; cmd.verrouiller(); majCombat();
}
function majCombat() { $('ennemi').querySelector('b').style.width = Math.max(0, combat.pv / combat.max * 100) + '%'; $('sante').querySelector('b').style.width = combat.vie / 12 * 100 + '%'; $('sante').classList.toggle('bas', combat.vie <= 4); }
function frapper() { const c = combat; if (!c || c.recharge > 0 || c.fini) return; c.recharge = .52; heros.jouer('poing', .5); sons.vent(); setTimeout(() => { if (!combat || c.fini) return; if (heros.position.distanceTo(c.p.position) < 1.5) { c.pv -= c.force; sons.coup(); camera.secousse = .35; c.p.jouer('touche', .45); if (c.etat !== 'elan' || Math.random() < .5) { c.etat = 'recul'; c.t = .5; } majCombat(); if (c.pv <= 0) fin(true); } }, 150); }
function esquiver() { const c = combat; if (!c || c.esquive > 0 || c.fini) return; c.esquive = .55; c.invincible = .42; heros.jouer('esquive', .5); sons.vent(); const [x, y] = cmd.direction(); c.dir = Math.hypot(x, y) > .1 ? camera.yaw + Math.atan2(-x, y) : heros.cap + Math.PI; }
async function fin(gagne) { const c = combat; c.fini = true; mode = 'action'; const perdant = gagne ? c.p : heros; perdant.pose = 'repos'; const t0 = performance.now(); await new Promise(r => { const k = () => { perdant.chute = Math.min(1, (performance.now() - t0) / 520); perdant.chute < 1 ? requestAnimationFrame(k) : r(); }; k(); }); sons.pas(true); if (gagne) heros.pose = 'repos'; $('ennemi').hidden = true; await attendre(1.1); const s = await agir('action/combat', { gagne, pv: c.vie }); combat = null;
  if (etat.fin) return finir(); if (c.qui !== 'agresseur') { const r = await agir('action/accuser', { suspect: c.qui }); if (r) return finir(); return reprendre(); } if (s) avis(s.phrase); reprendre(); setTimeout(() => { if (pnj.agresseur === c.p) { scene.remove(c.p.objet); delete pnj.agresseur; } }, 9000); }
function tourCombat(dt) {
  const c = combat, p = c.p, h = heros; c.recharge -= dt; c.invincible -= dt; const d = p.position.distanceTo(h.position);
  if (c.esquive > 0) { c.esquive -= dt; avancer(h, c.dir, 4.6 * dt * borne(c.esquive / .3, 0, 1), monde, [p]); h.vitesse = 0; h.tournerVers(p.position, dt, 12); } else deplacer(dt, h, cmd, camera, monde, [p], { vitesse: .95, regard: p.position });
  p.tournerVers(h.position, dt, 7); c.t -= dt; p.vitesse = 0;
  if (c.etat === 'approche') { if (d > 1.15) { p.vitesse = d > 2.6 ? 3.1 : 1.6; avancer(p, p.cap, p.vitesse * dt, monde, [h]); } else if (c.t <= 0) { c.etat = 'elan'; c.t = .55; p.jouer('elan', .6); } }
  else if (c.etat === 'elan') { if (c.t <= 0) { p.jouer('poing', .45); sons.vent(); c.etat = 'coup'; c.t = .16; } }
  else if (c.etat === 'coup') { if (c.t <= 0) { if (d < 1.55 && c.invincible <= 0) { c.vie = Math.max(0, c.vie - c.degats); sons.coup(); camera.secousse = .8; h.jouer('touche', .4); majCombat(); if (c.vie <= 0) return fin(false); } c.etat = 'approche'; c.t = .7 + Math.random() * .9; } }
  else if (c.etat === 'recul') { avancer(p, p.cap + Math.PI, 1.1 * dt * Math.max(0, c.t), monde, [h]); if (c.t <= 0) { c.etat = 'approche'; c.t = .35 + Math.random() * .5; } }
}

/* ==================== Accusation et fin ==================== */
function accuser(pre) { mode = 'panneau'; ui.accusation(etat, async c => { ui.fermer(true); mode = 'action'; const s = await agir('action/accuser', { suspect: c }); if (!s) return reprendre(); if (s.resiste) { if (!pnj[c]) { await voyage('commissariat'); } return lancerCombat(c); } finir(); }, pre); attendreFermeture(); }

/* ==================== Scènes cinématiques ==================== */
async function phrases(liste, qui, perso, voix = {}) { let suivant = sons.preparer(liste[0], voix.qui); for (const [n, t] of liste.entries()) { const son = await suivant; suivant = liste[n + 1] ? sons.preparer(liste[n + 1], voix.qui) : null; sousTitre(t, qui, 0); const d = sons.dire(t, son, perso, voix); await new Promise(r => { const m = setTimeout(r, son ? d * 1000 + 350 : 1500 + t.length * 58); passer = () => { clearTimeout(m); r(); }; }); passer = null; sons.taire(); } sousTitre(''); }
const couper = t => (t.match(/[^.!?…]+[.!?…]+["»]?\s*|[^.!?…]+$/g) ?? [t]).map(x => x.trim()).filter(Boolean).reduce((l, x) => { if (l.length && (l.at(-1) + x).length < 95) l[l.length - 1] += ' ' + x; else l.push(x); return l; }, []);
function libreDe(pos, vers) { const p = pos.clone(); for (let i = 0; i < 12 && monde.bouche(p.x, p.y, p.z, .12); i++) p.lerp(vers, .12); return p; }
async function intro() {
  mode = 'cine'; document.body.classList.add('cine'); const i = monde.info, c = monde.point(i.arene), ent = monde.point(i.entree), pol = pnj.policier; heros.position.copy(ent); heros.tournerVers(c, 1, 99); pol.position.copy(ent).add(V(.95, 0, .25)); monde.collision(pol.position); pol.tournerVers(ent, 1, 99); ui.touches([['Espace', 'passer']]);
  const haut = libreDe(V(c.x + 2.8, 2.5, c.z + 2.4), c.clone().setY(1.6)), haut2 = libreDe(V(c.x + 1.2, 2.0, c.z + 2.8), c.clone().setY(1.6)); plan = { de: haut, a: haut2, vise: c.clone().setY(.5), viseA: c.clone().setY(.2), t: 0, duree: 9, focal: 46 }; carton(); noir(0); sousTitre(`${etat.titre}`, `New York, ${etat.heure}`, 0); await new Promise(r => { const m = setTimeout(r, 4200); passer = () => { clearTimeout(m); r(); }; }); passer = null;
  pol.cible = heros; heros.cible = pol; pol.pose = 'parle'; const tp = pol.tete(), d = V().subVectors(ent, pol.position).setY(0).normalize(), l = V(d.z, 0, -d.x); plan = { de: libreDe(tp.clone().addScaledVector(d, 1.5).addScaledVector(l, .75), tp), a: libreDe(tp.clone().addScaledVector(d, 1.2).addScaledVector(l, .55), tp), vise: tp, viseA: tp, t: 0, duree: 14, focal: 36 }; await phrases(couper(etat.situation), 'Policier en faction', pol, { qui: 'policier', age: 34 });
  const th = heros.tete(), dh = V(Math.sin(heros.cap), 0, Math.cos(heros.cap)); heros.cible = c.clone().setY(.4); plan = { de: libreDe(th.clone().addScaledVector(dh, 1.5).add(V(.5, -.1, 0)), th), a: libreDe(th.clone().addScaledVector(dh, 1.25).add(V(.35, 0, 0)), th), vise: th, viseA: th, t: 0, duree: 6, focal: 38 }; pol.pose = 'repos'; await phrases([`Trois suspects. J'ai ${Math.round((etat.minutes_max - etat.minutes) / 60)} heures pour trouver qui ment.`], etat.joueur, heros, { qui: etat.heros, femme: etat.heros === 'inspectrice' });
  await noir(1); pol.cible = null; pol.position.copy(monde.point(i.policier)); pol.tournerVers(c, 1, 99); heros.cible = null; plan = null; camera.focal = 52; camera.yaw = heros.cap; noir(0); reprendre(); avis('Approchez-vous des repères jaunes et appuyez sur E. La souris tourne la caméra : cliquez une fois dans l\'image.', 'Pour commencer');
}
async function finir() {
  if (mode === 'fin') return; mode = 'fin'; suivi = null; ui.fermer(true); document.exitPointerLock?.(); document.body.classList.remove('face', 'lutte'); document.body.classList.add('cine'); const f = etat.fin; await noir(1); const accuse = f.accuse; await entrer('commissariat', { ou: [-1.6, -1.0] }); for (const c in etat.suspects) if (pnj[c]) { scene.remove(pnj[c].objet); delete pnj[c]; } const cap = pnj.capitaine, pol = pnj.policier; cap.position.copy(V(-.4, 0, 1.4)); monde.collision(cap.position);
  let marche = null; if (accuse) { const p = await Personnage.creer(etat.suspects[accuse].modele); scene.add(p.objet); p.pose = 'menotte'; p.humeur = f.victoire ? 'en_colere' : 'triste'; p.position.set(3.9, 0, -.6); pol.position.set(4.5, 0, -.25); const fin_ = V(-4.6, 0, -.1); marche = dt => { for (const q of [p, pol]) { const l = q.position.x > -4.2; q.vitesse = l ? .82 : 0; q.tournerVers(fin_, dt, 4); if (l) avancer(q, q.cap, q.vitesse * dt, monde, []); } }; pnj.accuse = p; heros.position.set(-1.5, 0, -.8); heros.cible = p; heros.tournerVers(p.position, 1, 99); cap.position.set(-.55, 0, -.95); cap.cible = p; cap.tournerVers(p.position, 1, 99); plan = { suit: p, de: V(-2.6, 1.65, 1.9), a: V(-3.4, 1.6, 2.6), vise: p.position, t: 0, duree: 15, focal: 40 }; }
  else { heros.position.set(-4.9, 0, .0); heros.cap = -Math.PI / 2; heros.pose = f.code === 'hors_service' ? 'repos' : 'triste'; cap.position.set(-3.6, 0, 1.0); cap.cible = heros; cap.tournerVers(heros.position, 1, 99); pol.position.set(2.8, 0, 3.4); plan = { de: V(-2.4, 1.7, -1.9), a: V(-3.2, 1.6, -1.5), vise: V(-4.9, 1.45, .1), viseA: V(-4.9, 1.5, 0), t: 0, duree: 16, focal: 40 }; }
  plan.marche = marche; heros.maj(.1); await noir(0); await phrases(couper(f.epilogue), '', null, { qui: 'capitaine', femme: true, age: 54 }); if (f.derniere_replique) { const p = accuse ? pnj.accuse : cap, s = accuse && etat.suspects[accuse], t = p.tete(), d = V(Math.sin(p.cap), 0, Math.cos(p.cap)); plan = { de: t.clone().addScaledVector(d, 1.5).add(V(0, 0, .4)), a: t.clone().addScaledVector(d, 1.2).add(V(0, 0, .3)), vise: t, viseA: t, t: 0, duree: 8, focal: 32, marche: null }; for (const q of [p, pol]) q.vitesse = 0; p.cible = cam3.position.clone(); await phrases([f.derniere_replique], s ? s.nom : 'Capitaine Delgado', p, { qui: s ? s.modele : 'capitaine', femme: s ? s.modele.startsWith('femme') : true, age: s?.age ?? 54 }); } document.body.classList.remove('cine'); $('hud').hidden = true; ui.bilan(etat, () => location.reload());
}

/* ==================== Touches ==================== */
cmd.ecoute = (code, champ) => {
  if (code === 'Escape') { if (ui.panneauOuvert()) { ui.fermer(); return; } if (mode === 'dialogue' && !conv?.occupe) return jeu.quitterDialogue(); if (mode === 'jeu') { mode = 'panneau'; ui.pause(options, () => { }, () => location.reload()); attendreFermeture(); } return; }
  if (champ) return; if ((mode === 'cine' || mode === 'fin') && ['Space', 'Enter', 'KeyE', 'Clic'].includes(code)) return passer?.();
  if (mode === 'panneau') { if (code === 'Tab' && !ui.panneauOuvert()) reprendre(); return; }
  if (mode === 'dialogue') { const n = { Digit1: 0, Digit2: 1, Digit3: 2 }[code]; if (n != null && conv && !conv.occupe && !ui.panneauOuvert()) conv.poser(conv.liste[n]); return; }
  if (mode === 'combat') { if (code === 'Clic' || code === 'KeyJ') frapper(); if (code === 'Space') esquiver(); return; }
  if (mode !== 'jeu' || occupe) return;
  if (code === 'KeyE') pres?.faire(); else if (code === 'Tab') { mode = 'panneau'; dossier('indices'); } else if (code === 'KeyT') { mode = 'panneau'; ui.actionLibre(libre); attendreFermeture(); } else if (code === 'KeyF') { instinct = 3 + etat.stats.observation; sons.vent(); } else { const n = { Digit1: 0, Digit2: 1, Digit3: 2 }[code]; if (n != null && etat.pistes[n]) suivre(etat.pistes[n]); }
};
$('vue').addEventListener('click', () => passer?.()); document.addEventListener('pointerlockchange', () => { if (!document.pointerLockElement && mode === 'jeu' && !ui.panneauOuvert() && document.hasFocus() && jeu.etaitVerrouille) { mode = 'panneau'; ui.pause(options, () => { }, () => location.reload()); attendreFermeture(); } jeu.etaitVerrouille = !!document.pointerLockElement; });

/* ==================== Repères à l'écran ==================== */
const marques = new Map(), _p = V();
function reperes(dt) {
  const vus = new Set(); instinct -= dt; pres = null; if (mode === 'jeu') {
    const l = interets(); let best = 9; for (const i of l) { const d = Math.hypot(i.pos.x - heros.position.x, i.pos.z - heros.position.z), dans = d < (i.rayon ?? 1.05); if (dans) { const a = Math.atan2(i.vise.x - cam3.position.x, i.vise.z - cam3.position.z) - camera.yaw, e = Math.abs(Math.atan2(Math.sin(a), Math.cos(a))), score = d + e * 1.2; if (e < 1.5 && score < best) { best = score; pres = i; } }
      const guide = suivi && i.guide && i.guide.type === suivi.type && (i.guide.cible === suivi.cible || i.guide.type === 'aller'); const nom = i.perso && !i.discret; const visible = guide || (!i.discret && (d < 4.2 || instinct > 0)); if (!visible) continue; _p.copy(i.vise); if (i.perso) _p.copy(i.perso.tete()).y += .32; const monde3 = _p.distanceTo(cam3.position); _p.project(cam3); let x = (_p.x * .5 + .5) * innerWidth, y = (-_p.y * .5 + .5) * innerHeight, derriere = _p.z > 1; const dehors = derriere || x < 20 || x > innerWidth - 20 || y < 20 || y > innerHeight - 20; if (dehors && !guide) continue; if (dehors) { if (derriere) { x = innerWidth - x; y = innerHeight; } x = borne(x, 40, innerWidth - 40); y = borne(y, 60, innerHeight - 110); }
      let m = marques.get(i.cle); if (!m) { m = ui.el('div'); $('etiquettes').append(m); marques.set(i.cle, m); } vus.add(i.cle); if (nom && !guide) { m.className = 'nom3d'; m.textContent = i.cle === 'capitaine' ? 'Capitaine Delgado' : etat.suspects[i.cle]?.nom ?? ''; m.style.transform = `translate(${x}px,${y}px) translate(-50%,-50%)`; } else { m.className = 'marque' + (guide ? ' guide' : ''); m.textContent = ''; m.style.transform = `translate(${x}px,${y}px) rotate(45deg) scale(${guide ? 1 : borne(2.6 / monde3, .45, 1)})`; } m.style.opacity = guide ? 1 : instinct > 0 ? 1 : borne((4.4 - d) / 1.6, 0, .95); }
  } for (const [k, m] of marques) if (!vus.has(k)) { m.remove(); marques.delete(k); } ui.invite(pres?.texte);
}

/* ==================== Boucle ==================== */
let avant = performance.now(), t = 0, lent = 0, images = 0, qualite = rendu.getPixelRatio(); jeu.gele = false;
/* Si le PC peine, on baisse la définition de l'image par étapes. */
function surveiller(dt) { lent += dt; if (++images < 90) return; if (lent / images > .030 && qualite > .7) { qualite = Math.max(.7, qualite - .25); rendu.setPixelRatio(qualite); dim(); } lent = images = 0; }
function tour(dt) {
  t += dt; if (!heros) return; const autres = Object.values(pnj);
  if (mode === 'jeu') { deplacer(dt, heros, cmd, camera, monde, autres); for (const p of autres) { if (!p.assis && !p.parole) { const d = p.position.distanceTo(heros.position); p.cible = d < 3 ? heros : null; } } } else if (mode === 'combat') tourCombat(dt); else heros.vitesse = 0;
  heros.maj(dt); for (const p of autres) p.maj(dt);
  if (plan) {
    plan.marche?.(dt);
    if (plan.perso) { const v = plan.perso.tete().add(plan.cote); v.y -= plan.serre ? .13 : .17; const pos = plan.pos.clone(); if (plan.serre) pos.lerp(v, .22); camera.cadrer(pos, v, plan.serre ? 27 : 33, dt, 1 - Math.exp(-dt * 5)); }
    else { plan.t += dt; const k = THREE.MathUtils.smoothstep(plan.t / plan.duree, 0, 1), v = plan.suit ? plan.suit.tete() : plan.vise.clone().lerp(plan.viseA, k); camera.pos.copy(plan.de).lerp(plan.a, k); camera.vise.copy(v); camera.focal = plan.focal; camera.poser(dt, 1.6); }
    cmd.dx = cmd.dy = 0;
  } else { camera.focal += (52 - camera.focal) * Math.min(1, dt * 5); if (mode === 'panneau') cmd.dx = cmd.dy = 0; camera.suivre(dt, monde, heros, cmd, mode === 'combat' ? combat.p.position : null); }
  const pr = plan ? null : heros; heros.objet.visible = !(pr && camera.d < .55); monde.maj(t, plan?.suit?.position ?? plan?.perso?.position ?? heros.position); reperes(dt); if (mode === 'jeu') rendu.domElement.style.cursor = 'default';
}
jeu.tour = tour; jeu.entrer = entrer; jeu.dessiner = () => rendu.render(scene, cam3); jeu.rendu = rendu;
rendu.setAnimationLoop(() => { const maintenant = performance.now(), reel = (maintenant - avant) / 1000, dt = Math.min(.05, reel); avant = maintenant; if (jeu.gele || !monde.groupe) return; if (mode === 'jeu' && document.hasFocus()) surveiller(reel); tour(dt); rendu.render(scene, cam3); });

/* ==================== Démarrage ==================== */
async function commencer(demande, chemin) {
  sons.reveiller(); options.appliquer(); $('accueil').hidden = true; accueil.arreter(); carton('Brigade Hudson', 'Connexion à l\'IA', .02); const suivi_ = setInterval(async () => { try { const a = await api('avancement'); if (!$('carton').hidden && a.texte) carton('Brigade Hudson', a.texte, a.part); } catch { } }, 700);
  try { const r = await api(chemin, demande); etat = r.etat; carton('Brigade Hudson', 'Installation du décor', 1); clearInterval(suivi_); heros = await Personnage.creer(etat.heros); scene.add(heros.objet); await entrer(etat.lieu); if (etat.fin) { carton(); return finir(); } for (const l of Object.values(etat.lieux)) if (l.decor !== monde.nom) monde.cache[l.decor] ??= await monde.lire(l.decor); for (const s of Object.values(etat.suspects)) precharger(s.modele); precharger('agresseur'); if (chemin === 'nouvelle') await intro(); else { carton(); noir(0); reprendre(); if (etat.combat) lancerCombat('agresseur'); } }
  catch (e) { clearInterval(suivi_); console.error(e); carton(); $('accueil').hidden = false; accueil.afficher(infos, commencer, e.message); }
}
infos = await api('accueil').catch(e => ({ erreur: e.message, modeles: [], univers: {}, difficultes: {}, caracteristiques: {}, sauvegardes: [] })); $('noir').style.opacity = 0; sons.reglerElevenLabs(!!infos.voix, m => avis(m, 'Voix')); accueil.afficher(infos, commencer);
