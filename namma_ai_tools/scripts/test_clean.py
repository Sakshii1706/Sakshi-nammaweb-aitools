import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
module_path = ROOT / 'quiz_app.py'
spec = importlib.util.spec_from_file_location('quiz_app', str(module_path))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

sample = ROOT / 'sample.pdf'
with open(sample, 'rb') as f:
    raw = mod.extract_text_from_pdf(f)

print('--- RAW EXTRACT (first 600 chars) ---')
print(raw[:600])
print('\n--- CLEANED (first 600 chars) ---')
print(mod.clean_text(raw)[:600])
