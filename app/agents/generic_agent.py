# app/agents/generic_agent.py
import os
import json
import sqlite3
from .base_agent import BaseAgent
from app.utils.hashing import sha256_file
from datetime import datetime

class GenericAgent(BaseAgent):
    """
    Simple generic agent: scans a directory for common artifact files and returns structured artifacts.
    """

    def discover_artifacts(self):
        artifacts = []
        for root, _, files in os.walk(self.source_path):
            for fname in files:
                lower = fname.lower()
                path = os.path.join(root, fname)
                if lower.endswith(".sqlite") or lower.endswith(".db") or "history" in lower:
                    artifacts.append({'type': 'sqlite', 'path': path})
                elif lower.endswith(".json"):
                    artifacts.append({'type': 'json', 'path': path})
                elif lower.endswith(".txt") or lower.endswith(".log"):
                    artifacts.append({'type': 'log', 'path': path})
                elif lower.endswith(".dmp") or lower.endswith(".mem") or lower.endswith(".raw"):
                    artifacts.append({'type': 'memory_dump', 'path': path})
                else:
                    try:
                        size = os.path.getsize(path)
                        if size < 200 * 1024:  # <200KB, assume text
                            artifacts.append({'type': 'text_small', 'path': path})
                    except Exception:
                        pass
        return artifacts

    def extract(self):
        results = []
        for item in self.discover_artifacts():
            p = item['path']
            meta = {'sha256': None}
            try:
                meta['sha256'] = sha256_file(p)
            except Exception:
                meta['sha256'] = None

            if item['type'] in ('log', 'text_small'):
                try:
                    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    results.append({'type': 'text', 'path': p, 'content': content, 'meta': meta})
                except Exception:
                    continue
            elif item['type'] == 'json':
                try:
                    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
                        js = json.load(f)
                    results.append({'type': 'json', 'path': p, 'content': js, 'meta': meta})
                except Exception:
                    continue
            elif item['type'] in ('sqlite',):
                try:
                    conn = sqlite3.connect(f'file:{p}?mode=ro', uri=True)
                    cursor = conn.cursor()
                    tables = [r[0] for r in cursor.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()]
                    # try to export up to 500 rows from known tables
                    exported = {}
                    for candidate in ('urls','history','visits','moz_places'):
                        if candidate in tables:
                            try:
                                rows = cursor.execute(f"SELECT * FROM {candidate} LIMIT 500;").fetchall()
                                exported[candidate] = rows
                            except Exception:
                                continue
                    results.append({'type': 'sqlite', 'path': p, 'tables': exported, 'meta': meta, 'tables_list': tables})
                    conn.close()
                except Exception:
                    continue
            elif item['type'] == 'memory_dump':
                results.append({'type': 'memory_dump', 'path': p, 'meta': meta})
        return results
