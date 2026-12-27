"""Sandbox entrypoint: copy PREDICTED.json to /output/PREDICTED.json."""
import os, shutil
os.makedirs("/output", exist_ok=True)
shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json"),
                "/output/PREDICTED.json")
