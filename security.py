"""Persistent local keys; separate the database and keys in production."""
import os, pathlib, secrets
from cryptography.fernet import Fernet

def persistent_key(name, factory):
    value=os.getenv(name)
    if value: return value
    directory=pathlib.Path(os.getenv('KEY_DIR', str(pathlib.Path(os.getenv('DATABASE','freshtrack.db')).resolve().parent / '.keys')))
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    path=directory/name
    try:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f: f.write(factory())
    except FileExistsError: pass
    return path.read_text().strip()

def cipher(): return Fernet(persistent_key('WELLNESS_KEY',lambda:Fernet.generate_key().decode()).encode())
