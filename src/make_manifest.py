"""Record SHA-256 of every raw file. Run after all downloads finish."""
import hashlib, datetime, pandas as pd
from pathlib import Path

rows = [{"file": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
         "bytes": p.stat().st_size, "recorded": datetime.date.today().isoformat()}
        for p in sorted(Path("data/raw").rglob("*")) if p.is_file()]
pd.DataFrame(rows).to_csv("MANIFEST.csv", index=False)
print(len(rows), "files recorded")
