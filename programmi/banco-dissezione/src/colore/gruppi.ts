// RIFINIRE UN GRUPPO NELLO SPEZZATO (Nico 24/12: «prima di salvare il gruppo o dopo deve essere possibile rifinire la
// selezione con gli strumenti soliti»). La scelta azzurra si aggiunge al gruppo acceso: va nel pezzo acceso che la
// tocca di più (punti saldati in comune), così non nascono pezzi inutili; se non ne tocca nessuno diventa un pezzo
// nuovo. Solo conti, niente pagina.

/** Il pezzo acceso che tocca di più i triangoli scelti (quelli che non sono già suoi), o null se nessuno li tocca. */
export function doveAggiungere (sald: Uint32Array, nv: number, accesi: { id: string; f: Uint8Array }[], scelti: Uint8Array): string | null {
  if (!accesi.length) return null
  const di = new Int32Array(nv).fill(-1)
  accesi.forEach((p, i) => { for (let t = 0; t < p.f.length; t++) if (p.f[t]) for (let k = 0; k < 3; k++) di[sald[t * 3 + k]] = i })
  const tocchi = new Float64Array(accesi.length)
  for (let t = 0; t < scelti.length; t++) {
    if (!scelti[t]) continue
    for (let k = 0; k < 3; k++) { const i = di[sald[t * 3 + k]]; if (i >= 0 && !accesi[i].f[t]) tocchi[i]++ }
  }
  let meglio = -1
  for (let i = 0; i < tocchi.length; i++) if (tocchi[i] > 0 && (meglio < 0 || tocchi[i] > tocchi[meglio])) meglio = i
  return meglio < 0 ? null : accesi[meglio].id
}
