// MOTION (MIT, ≈30 KB) per i movimenti che seguono la mano: trascinamenti con molla, gesti, entrate a cascata.
// Si importa solo nelle pagine che lo usano davvero (diventa parte del loro file, non di quello principale).
// Le durate si prendono da durata() di kit/movimento.ts, che segue il tema.

export { motion, AnimatePresence, useReducedMotion } from 'motion/react'
