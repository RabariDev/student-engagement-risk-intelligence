"""Container entry point. Same paths in train, API and MLflow containers."""
import subprocess
import sys

subprocess.run([sys.executable, "run_pipeline.py"], check=True)
subprocess.run([sys.executable, "-m", "src.admission"], check=True)
