/* SONS.JS : tous les sons sont fabriqués par le navigateur, sans fichier audio. */
let ctx = null, sortie, fond, voixActive = false;
export function reveiller() {
  if (ctx) { ctx.resume(); return; }
  ctx = new AudioContext(); sortie = ctx.createGain(); sortie.gain.value = .55; sortie.connect(ctx.destination);
  const n = ctx.sampleRate * 4, b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0); let v = 0; for (let i = 0; i < n; i++) { v = (v + .02 * (Math.random() * 2 - 1)) / 1.02; d[i] = v * 3.5 * Math.min(1, i / 4000, (n - i) / 4000); }
  const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 340; fond = ctx.createGain(); fond.gain.value = .16; s.connect(f).connect(fond).connect(sortie); s.start();
}
export const volume = v => { if (sortie) sortie.gain.value = v; };
export const ambiance = nom => { if (fond) fond.gain.setTargetAtTime({ ruelle: .34, entrepot: .24, bar: .14 }[nom] ?? .12, ctx.currentTime, .8); };
function souffle(freq, duree, gain, type = 'lowpass', q = 1) { if (!ctx) return; const n = Math.floor(ctx.sampleRate * duree), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 2.5; const s = ctx.createBufferSource(); s.buffer = b; const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = freq; f.Q.value = q; const g = ctx.createGain(); g.gain.value = gain; s.connect(f).connect(g).connect(sortie); s.start(); }
function note(freq, quand, duree, gain, type = 'triangle') { if (!ctx) return; const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime + quand; o.type = type; o.frequency.value = freq; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(gain, t + .015); g.gain.exponentialRampToValueAtTime(.0005, t + duree); o.connect(g).connect(sortie); o.start(t); o.stop(t + duree + .05); }
export const pas = course => souffle(course ? 420 : 300, .09, course ? .34 : .2);
export const indice = () => { note(196, 0, 1.8, .22); note(293.7, .14, 1.9, .2); note(349.2, .3, 2.2, .18); };
export const revelation = () => { note(110, 0, 2.6, .3, 'sine'); note(155.6, .05, 2.4, .16); note(233.1, .22, 2.4, .12); };
export const coup = () => { souffle(900, .12, .8, 'bandpass', .8); note(78, 0, .16, .7, 'sine'); };
export const vent = () => souffle(1500, .16, .25, 'bandpass', 2);
export const porte = () => { souffle(240, .3, .7); note(92, .02, .22, .35, 'sine'); };
export const clic = () => souffle(2600, .03, .18, 'highpass');
export const papier = () => souffle(3200, .2, .16, 'bandpass', .6);
export const alarme = () => { note(98, 0, 1.2, .4, 'sawtooth'); note(103.8, 0, 1.2, .3, 'sawtooth'); };
/* ---- Voix ----
   Avec une clé ElevenLabs, chaque personnage a une vraie voix. Sans clé, ou en cas de panne, c'est la voix du navigateur. */
let elevenlabs = false, prevenir = () => { }, enCours = null;
export const activerVoix = v => { voixActive = v; if (!v) taire(); };
export function reglerElevenLabs(actif, siProbleme) { elevenlabs = actif; if (siProbleme) prevenir = siProbleme; }
/* Prépare la phrase AVANT de l'afficher : le son et le texte arrivent ensemble. Retourne null si la voix n'est pas prête. */
export async function preparer(texte, qui) {
  if (!voixActive || !elevenlabs || !qui || !ctx) return null;
  try {
    const r = await fetch('/api/voix', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ texte, qui }), signal: AbortSignal.timeout(6000) });
    if (!r.ok) { const e = (await r.json().catch(() => ({}))).erreur ?? 'Voix indisponible.'; if (elevenlabs) { elevenlabs = false; prevenir(e); } return null; }
    return await ctx.decodeAudioData(await r.arrayBuffer());
  } catch { return null; }                   // trop lent : le jeu n'attend pas
}
/* Joue la phrase et fait bouger la bouche du personnage. Retourne sa durée en secondes. */
export function dire(texte, son, perso, { femme = false, age = 40 } = {}) {
  taire(); const estimee = Math.min(9, .5 + texte.length * .058);
  if (son) {
    const s = ctx.createBufferSource(), a = ctx.createAnalyser(), g = ctx.createGain(); s.buffer = son; a.fftSize = 512; g.gain.value = 1.5; s.connect(a).connect(g).connect(sortie); s.start(); enCours = s;
    if (perso) { const d = new Uint8Array(a.fftSize); perso.parole = son.duration; perso.volume = () => { a.getByteTimeDomainData(d); let v = 0; for (const x of d) v += (x - 128) ** 2; return Math.min(1, Math.sqrt(v / d.length) / 22); }; s.onended = () => { perso.volume = null; perso.parole = 0; }; }
    return son.duration;
  }
  if (perso) { perso.volume = null; perso.parole = estimee; }
  if (voixActive && window.speechSynthesis) { const m = new SpeechSynthesisUtterance(texte); m.lang = 'fr-FR'; const voix = speechSynthesis.getVoices().filter(v => v.lang.startsWith('fr')), noms = femme ? /hortense|julie|denise|eloise|vivienne|female|amelie/i : /paul|claude|henri|remy|male|thomas/i; m.voice = voix.find(v => noms.test(v.name)) ?? voix[0] ?? null; m.pitch = (femme ? 1.05 : .82) - (age > 55 ? .12 : 0); m.rate = age > 55 ? .95 : 1.05; m.volume = sortie?.gain.value ? 1 : 0; speechSynthesis.speak(m); }
  return estimee;
}
export function taire() { window.speechSynthesis?.cancel(); try { enCours?.stop(); } catch { } enCours = null; }
