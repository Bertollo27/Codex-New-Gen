// UN BIT PER TRIANGOLO in testo (base64): così una zona di un modello da un milione di triangoli pesa 160 KB nel
// fascicolo. Funzioni pure, uguali nella pagina e nel programma.

export function impacchetta (f: Uint8Array): string {
  const b = new Uint8Array(Math.ceil(f.length / 8))
  for (let i = 0; i < f.length; i++) if (f[i]) b[i >> 3] |= 1 << (i & 7)
  let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000))
  return btoa(s)
}

export function spacchetta (testo: string, n: number): Uint8Array {
  const s = atob(testo), f = new Uint8Array(n)
  if (s.length !== Math.ceil(n / 8)) throw new Error(`lunghezza ${s.length} invece di ${Math.ceil(n / 8)}`)
  for (let i = 0; i < n; i++) if (s.charCodeAt(i >> 3) & (1 << (i & 7))) f[i] = 1
  return f
}

/** Un byte per triangolo (le famiglie dei pattern) in testo. */
export function byteInTesto (b: Uint8Array): string {
  let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000))
  return btoa(s)
}
export function testoInByte (t: string, n: number): Uint8Array {
  const s = atob(t); if (s.length !== n) throw new Error(`lunghezza ${s.length} invece di ${n}`)
  const b = new Uint8Array(n); for (let i = 0; i < n; i++) b[i] = s.charCodeAt(i)
  return b
}
