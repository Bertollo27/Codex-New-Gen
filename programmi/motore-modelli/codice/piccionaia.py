# Piccionaia: lanciatore del generatore comune degli annessi (codice/annesso.py). Uso: python3 piccionaia.py SEME CARTELLA
import os, runpy; os.environ["ANNESSO"] = "piccionaia"
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "annesso.py"), run_name="__main__")
