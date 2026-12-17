// R3bis: il ciclo della tenuta senza scatto. Il campione salta da «fine tenuta» a «pieno»: se le due onde non
// combaciano si sente un clic a ogni giro. Come nel motore della libreria (dissolvenza incrociata di 0,1 s), la coda
// del tratto in ciclo si fonde con quello che c'è appena prima di «pieno»: al salto l'onda continua identica.
/** Restituisce una copia del campione con il ciclo [da, a) (in campioni) cucito su «cf» campioni. */
export function cuciCiclo(x: Float32Array, da: number, a: number, cf: number): Float32Array {
  const y = x.slice(); const n = Math.min(cf, da, a - da >> 1)
  for (let i = 0; i < n; i++) {
    const t = (i + 1) / (n + 1), k = a - n + i
    // potenza costante: seno/coseno
    y[k] = x[k] * Math.cos(t * Math.PI / 2) + x[da - n + i] * Math.sin(t * Math.PI / 2)
  }
  return y
}
