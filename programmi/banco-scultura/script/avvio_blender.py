# Avvio degli script col Blender del banco: Blender passa i propri argomenti prima di «--»; qui si tengono solo quelli
# dopo, così lo script vede sys.argv = [script, argomenti…] come se fosse lanciato da solo con Python.
import runpy, sys
resto = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if not resto: sys.exit('avvio_blender: manca lo script da lanciare')
sys.argv = resto
runpy.run_path(resto[0], run_name='__main__')
