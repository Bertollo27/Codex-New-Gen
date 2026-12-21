// Nelle prove nella finestra: con le schede (Nico 21/12) la prima finestra è la striscia; la pagina del Banco è la
// scheda davanti. Restituisce la pagina della prima scheda (banco://…), aspettando che ci sia.
module.exports = async function paginaBanco (app, attesaMs = 60000) {
  const ctx = app.context(), fine = Date.now() + attesaMs
  for (;;) {
    const p = ctx.pages().find((x) => x.url().startsWith('banco://app/pagina/'))
    if (p) return p
    if (Date.now() > fine) throw new Error('nessuna scheda del Banco: ' + ctx.pages().map((x) => x.url()).join(', '))
    await new Promise((ok) => setTimeout(ok, 200))
  }
}
module.exports.striscia = (app) => app.firstWindow()
