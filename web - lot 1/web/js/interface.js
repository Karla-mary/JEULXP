/* INTERFACE.JS : tout ce qui s'affiche par-dessus la 3D. */
import * as sons from './sons.js';
import { montrer } from './objets.js';
export const $ = id => document.getElementById(id);
/* Espaces insécables : « : », « ? » et « ! » ne passent jamais seuls à la ligne. */
export const fr = t => typeof t === 'string' ? t.replace(/ ([:;!?»])/g, '\u00a0$1').replace(/« /g, '«\u00a0') : t;
/* Crée un élément HTML. Les textes passent par textContent : ceux de l'IA ne peuvent pas casser la page. */
export function el(balise, attributs = {}, ...enfants) {
  const e = document.createElement(balise);
  for (const [c, v] of Object.entries(attributs)) { if (c.startsWith('on')) e.addEventListener(c.slice(2), v); else if (c === 'classe') e.className = v; else if (c.startsWith('aria-')) e.setAttribute(c, v); else if (v === true) e.setAttribute(c, ''); else if (v !== false && v != null) e.setAttribute(c, v); }
  e.append(...enfants.flat().filter(x => x != null && x !== false).map(fr)); return e;
}
export async function api(chemin, donnees) {
  const r = await fetch('/api/' + chemin, donnees ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(donnees) } : undefined).catch(() => { throw new Error('Le jeu ne répond plus. Vérifiez que la fenêtre noire est toujours ouverte.'); });
  const j = await r.json().catch(() => ({ erreur: 'Erreur inattendue du serveur. Regardez la fenêtre noire.' })); if (j.erreur && chemin !== 'accueil') throw new Error(j.erreur); return j;
}
export function avis(texte, titre, alerte) { const a = el('div', { classe: 'avis' + (alerte ? ' alerte' : '') }, titre && el('b', {}, titre), texte); $('avis').append(a); while ($('avis').children.length > 3) $('avis').firstChild.remove(); setTimeout(() => a.remove(), 5200 + texte.length * 25); }
let minuterie; export function sousTitre(texte, qui = '', duree) { clearTimeout(minuterie); const s = $('sous-titre'); s.hidden = !texte; if (!texte) return; s.children[0].textContent = qui; s.children[1].textContent = fr(texte); if (duree !== 0) minuterie = setTimeout(() => s.hidden = true, duree ?? 1800 + texte.length * 55); }
export const noir = v => { $('noir').style.opacity = v; return new Promise(r => setTimeout(r, 520)); };
export function carton(titre, texte, part) { const c = $('carton'); c.hidden = !titre; if (titre) c.replaceChildren(el('b', {}, titre), el('span', {}, texte ?? ''), part != null && el('div', { classe: 'barre' }, el('i', { style: `width:${part * 100}%` })) || ''); }

/* ---- Affichage permanent ---- */
export function majHud(e, suivie) {
  $('hud').hidden = false; $('heure').textContent = e.heure; const reste = e.minutes_max - e.minutes; $('heure').classList.toggle('presse', reste <= 90); $('lieu').textContent = e.lieux[e.lieu].nom;
  $('objectif').textContent = fr(reste <= 90 ? `Plus que ${reste} minutes avant de perdre l'affaire. Pensez à accuser quelqu'un.` : `Trouver qui a tué ${e.victime.nom}. Temps restant : ${Math.floor(reste / 60)} h ${String(reste % 60).padStart(2, '0')}.`);
  $('sante').querySelector('b').style.width = e.pv / 12 * 100 + '%'; $('sante').classList.toggle('bas', e.pv <= 4);
  $('pistes').replaceChildren(...e.pistes.map((p, i) => el('div', { classe: 'piste' + (suivie && suivie.type === p.type && suivie.cible === p.cible ? ' suivie' : '') }, el('kbd', {}, i + 1), p.texte)));
}
export const touches = l => $('touches').replaceChildren(...l.map(([k, t]) => el('span', {}, el('kbd', {}, k), t)));
export function invite(texte, touche = 'E') { const i = $('invite'); i.hidden = !texte; if (texte) i.replaceChildren(el('kbd', {}, touche), texte); }

/* ---- Panneaux ---- */
let fermeture = null, arret = null;
export const panneauOuvert = () => !$('panneau').hidden;
export function ouvrir(contenu, { petite, fermer = true, quand } = {}) {
  arret?.(); arret = null; fermeture = fermer ? quand ?? (() => {}) : null; const f = el('section', { classe: 'feuille' + (petite ? ' petite' : ''), role: 'dialog', 'aria-modal': 'true' }, contenu); $('panneau').replaceChildren(f); $('panneau').hidden = false; document.exitPointerLock?.(); sons.papier(); (f.querySelector('input,[autofocus]') ?? f.querySelector('button'))?.focus(); return f;
}
export function fermer(force) { if ($('panneau').hidden || (!fermeture && !force)) return false; arret?.(); arret = null; const q = fermeture; fermeture = null; $('panneau').hidden = true; $('panneau').replaceChildren(); q?.(); return true; }
const entete = (titre, sous) => el('header', {}, el('div', {}, el('h2', {}, titre), sous && el('p', {}, sous)), el('button', { classe: 'bouton second', onclick: () => fermer() }, 'Fermer'));

export function trouvaille(t) { return new Promise(r => { const c = el('canvas'); ouvrir([el('div', { classe: 'trouvaille' }, c, el('div', {}, el('h2', {}, t.nom), el('p', {}, t.description), el('button', { classe: 'bouton', autofocus: true, onclick: () => fermer() }, t.type === 'cle' ? 'Prendre la clé' : 'Mettre sous scellé')))], { petite: true, quand: r }); arret = montrer(c, t.objet); }); }

export function dossier(e, actions, onglet = 'indices') {
  const corps = el('div'), barre = el('div', { classe: 'onglets', role: 'tablist' });
  const pages = {
    indices: ['Indices', () => { const l = Object.entries(e.indices); return l.length || e.cle ? el('div', { classe: 'grille' }, e.cle && el('div', { classe: 'carte' }, objet('cle'), el('b', {}, 'Clé étiquetée'), `Ouvre « ${e.lieux.lieu_4.nom} ».`), l.map(([c, i]) => el('div', { classe: 'carte' }, objet(i.objet), el('b', {}, i.nom), i.description, i.analyse ? el('span', { classe: 'lien' }, `Laboratoire : lié à ${i.lien}`) : el('button', { classe: 'bouton', onclick: () => actions.analyser(c) }, 'Envoyer au laboratoire (30 min)')))) : el('p', {}, 'Aucun indice pour le moment. Approchez-vous des repères jaunes et appuyez sur E pour fouiller.'); }],
    suspects: ['Suspects', () => el('div', { classe: 'grille' }, Object.entries(e.suspects).map(([c, s]) => el('div', { classe: 'carte' }, el('b', {}, s.nom), `${s.profession}, ${s.age} ans. « ${s.lien} »`, s.alibi ? el('span', {}, `Alibi : ${s.alibi}`) : el('span', {}, 'Alibi inconnu.'), s.secret && el('span', { classe: 'lien' }, s.secret), el('span', {}, s.lieu === 'commissariat' ? 'En salle d\'interrogatoire.' : `Se trouve ici : ${e.lieux[s.lieu].nom}.`), s.lieu !== 'commissariat' && el('button', { classe: 'bouton second', onclick: () => actions.convoquer(c) }, 'Convoquer au commissariat (40 min)'))))],
    affaire: ['Affaire', () => el('div', { classe: 'grille' }, el('div', { classe: 'carte' }, el('b', {}, e.victime.nom), `${e.victime.profession}. ${e.victime.description}`, el('span', {}, `Cause du décès : ${e.arme}.`)), el('div', { classe: 'carte' }, el('b', {}, 'Objectif'), `Réunir au moins ${e.requis} preuves contre la bonne personne avant la fin du temps.`, el('span', {}, 'Une preuve : un indice qui mène au coupable, ou son secret avoué.')), el('div', { classe: 'carte' }, el('b', {}, 'Arrestation'), 'C\'est définitif : l\'enquête s\'arrête là.', el('button', { classe: 'bouton', onclick: () => actions.accuser() }, 'Accuser quelqu\'un')))],
    journal: ['Journal', () => el('div', { classe: 'journal' }, [...e.journal].reverse().map(t => el('div', {}, el('b', {}, t.heure), el('p', {}, t.phrase, t.recit && el('em', {}, t.recit))))) ],
  };
  const objet = nom => { const c = el('canvas'); setTimeout(() => montrer(c, nom, false), 30); return c; };
  const aller = k => { for (const b of barre.children) b.setAttribute('aria-selected', b.dataset.k === k); corps.replaceChildren(pages[k][1]()); };
  for (const k in pages) barre.append(el('button', { role: 'tab', 'data-k': k, onclick: () => { sons.clic(); aller(k); } }, pages[k][0])); ouvrir([entete(e.titre, `${e.heure}, ${e.lieux[e.lieu].nom}`), barre, corps]); aller(onglet);
}
export function carte(e, aller) { ouvrir([entete('Où aller ?', 'Chaque trajet prend 30 minutes.'), el('div', { classe: 'grille' }, Object.entries(e.lieux).filter(([c]) => c !== e.lieu).map(([c, l]) => { const s = Object.values(e.suspects).filter(s => s.lieu === c).map(s => s.nom), ferme = l.verrouille && !e.cle; return el('div', { classe: 'carte' }, el('img', { src: `decors/${l.decor}.jpg`, alt: '' }), el('b', {}, l.nom), ferme ? 'Fermé à clé. Il faut trouver la clé.' : l.visite ? `Déjà visité, ${l.fouilles.length} endroit(s) fouillé(s).` : 'Pas encore visité.', s.length ? el('span', {}, `Sur place : ${s.join(', ')}.`) : null, el('button', { classe: 'bouton', disabled: ferme, onclick: () => aller(c) }, 'S\'y rendre')); }))]); }
export function accusation(e, choisir, preselection) { ouvrir([entete('Porter une accusation', `C'est définitif. Il faut au moins ${e.requis} preuves contre la bonne personne.`), el('div', { classe: 'grille' }, Object.entries(e.suspects).map(([c, s]) => { const i = Object.values(e.indices).filter(i => i.lien === s.nom).length; return el('div', { classe: 'carte', style: c === preselection ? 'outline:3px solid var(--marine)' : null }, el('b', {}, s.nom), s.profession, el('span', {}, `Indices reliés par le laboratoire : ${i}`), el('span', {}, s.secret ? 'A avoué son secret.' : s.alibi ? 'A donné un alibi.' : 'Jamais entendu.'), el('button', { classe: 'bouton', onclick: () => choisir(c) }, 'Arrêter cette personne')); }))]); }
export function actionLibre(envoyer) { const champ = el('input', { type: 'text', maxlength: 240, placeholder: 'Par exemple : j\'appelle un ami journaliste', 'aria-label': 'Votre action' }); ouvrir([entete('Que faites-vous ?', 'Écrivez n\'importe quelle action. Le maître du jeu décide de ce qui se passe.'), el('form', { classe: 'saisie', onsubmit: ev => { ev.preventDefault(); if (champ.value.trim()) envoyer(champ.value.trim()); } }, champ, el('button', { classe: 'bouton' }, 'Agir'))], { petite: true }); }
export function pause(opts, reprendre, quitter) {
  const regler = (nom, texte) => el('button', { classe: 'ligne', 'aria-pressed': opts[nom], onclick: ev => { opts[nom] = !opts[nom]; opts.appliquer(); ev.currentTarget.lastChild.textContent = opts[nom] ? 'oui' : 'non'; } }, texte + ' : ', el('b', {}, opts[nom] ? 'oui' : 'non'));
  const aide = [['Z Q S D', 'se déplacer'], ['Souris', 'regarder autour'], ['Maj', 'courir'], ['E', 'fouiller, parler, sortir'], ['F', 'instinct : montrer ce qui reste à voir'], ['T', 'écrire une action libre'], ['Tab', 'ouvrir le dossier'], ['1 2 3', 'suivre une piste'], ['Clic ou J', 'frapper'], ['Espace', 'esquiver']];
  ouvrir([el('header', {}, el('h2', {}, 'Pause')), el('div', { classe: 'journal' }, aide.map(([k, t]) => el('div', { style: 'grid-template-columns:130px 1fr;padding-top:6px' }, el('b', {}, k), t))), el('div', { style: 'display:grid;gap:8px;margin:18px 0' }, regler('son', 'Sons'), regler('voix', 'Voix des personnages'), regler('inverse', 'Souris verticale inversée')), el('div', { classe: 'rangee' }, el('button', { classe: 'bouton', onclick: () => fermer(), autofocus: true }, 'Reprendre'), el('button', { classe: 'bouton second', onclick: quitter }, 'Recommencer une partie')), el('p', { style: 'margin-top:12px;font-size:14.5px' }, 'La partie est sauvegardée après chaque action.')], { petite: true, quand: reprendre });
}
export function bilan(e, recommencer) { const f = e.fin, c = e.suspects[f.coupable], l = (a, b) => el('tr', {}, el('td', {}, a), el('td', {}, b)); ouvrir([el('p', { classe: 'resultat' + (f.victoire ? '' : ' defaite') }, f.nom), el('p', {}, f.epilogue), el('table', { classe: 'bilan' }, l('Résultat', `${f.victoire ? 'Victoire' : 'Défaite'}. ${f.resume}`), l('Coupable', `${c.nom}, ${c.profession}. ${f.mobile}`), l('Indices trouvés', `${Object.keys(e.indices).length} sur 6`), l('Heure de fin', e.heure), l('Score', `${e.score} points`)), el('button', { classe: 'bouton', onclick: recommencer }, 'Nouvelle enquête')], { fermer: false }); }

/* ---- Conversation ---- */
export class Conversation {
  constructor(s, { poser, montrerIndice, quitter }) {
    this.texte = el('p'); this.jauge = el('b'); this.boutons = el('div', { classe: 'choix' }); this.champ = el('input', { type: 'text', maxlength: 240, placeholder: 'Ou posez votre propre question', 'aria-label': 'Votre question' }); this.poser = poser;
    this.montrer = el('button', { type: 'button', classe: 'bouton', onclick: montrerIndice }, 'Montrer un indice'); this.sortir = el('button', { type: 'button', classe: 'bouton second', onclick: quitter }, 'Partir'); this.envoi = el('button', { classe: 'bouton' }, 'Demander');
    $('dialogue').replaceChildren(el('div', { classe: 'replique' }, el('header', {}, `${s.nom}, ${s.profession}`, el('span', { classe: 'tension', title: 'À la première marque, le suspect donne son alibi. À la seconde, il avoue son secret.' }, 'Tension', el('i', {}, this.jauge))), this.texte), this.boutons, el('form', { classe: 'saisie', onsubmit: ev => { ev.preventDefault(); const v = this.champ.value.trim(); if (v && !this.occupe) poser(v); } }, this.champ, this.envoi, this.montrer, this.sortir)); $('dialogue').hidden = false; this.questions(s.questions); this.tension(s.tension);
  }
  tension(v) { this.jauge.style.width = v + '%'; }
  questions(l) { this.liste = l; this.boutons.replaceChildren(...l.map((q, i) => el('button', { onclick: () => !this.occupe && this.poser(q) }, el('kbd', {}, i + 1), q))); }
  attendre(v, question) { this.occupe = v; for (const b of [...this.boutons.children, this.envoi, this.montrer, this.sortir]) b.disabled = v; if (v) { this.champ.value = ''; this.texte.textContent = fr(`Vous : « ${question} »`); this.texte.className = 'attente'; } else this.texte.className = ''; }
  ecrire(t) { clearInterval(this.m); let n = 0; this.m = setInterval(() => { n += 2; this.texte.textContent = fr(t).slice(0, n); if (n >= t.length) clearInterval(this.m); }, 24); this.complet = t; }
  fermer() { clearInterval(this.m); $('dialogue').hidden = true; $('dialogue').replaceChildren(); }
}
export function choisirIndice(e, choisir) { const l = Object.entries(e.indices); ouvrir([entete('Quel indice montrer ?', 'Le bon indice fait monter la tension d\'un coup.'), l.length ? el('div', { style: 'display:grid;gap:8px' }, l.map(([c, i]) => el('button', { classe: 'ligne', onclick: () => choisir(c, i) }, el('span', {}, el('b', {}, i.nom + '. '), i.description, i.lien ? ` Lié à ${i.lien}.` : '')))) : el('p', {}, 'Vous n\'avez encore rien trouvé.')], { petite: true }); }
