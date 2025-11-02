import os
import json
import time
import numpy as np
import pandas as pd
from datetime import datetime
from fastapi import FastAPI
from pydantic import BaseModel

from app.agents.generic_agent import GenericAgent
from app.modules.memory_scan import scan_memory
from app.modules.nlp_relevance import RelevanceScorer
from app.modules.timeline import cluster_timestamps
from app.modules.anomaly import BehaviorModel

app = FastAPI(title="Forensic Triage Orchestrator (demo)")

from typing import List, Optional
from pydantic import BaseModel

class TriageRequest(BaseModel):
    source_path: str
    keywords: List[str] = []
    yara_rule_path: Optional[str] = None

def save_report(report, out_dir="reports"):
    os.makedirs(out_dir, exist_ok=True)
    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    path = os.path.join(out_dir, f"triage_report_{ts}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return path

@app.post("/triage/run")
def run_triage(req: TriageRequest):
    src = req.source_path
    if not os.path.isdir(src):
        return {"error": "source_path must be a directory with artifacts"}

    # Agent extraction
    agent = GenericAgent(src)
    artifacts = agent.extract()

    # NLP relevance
    texts = [a for a in artifacts if a.get('content') and isinstance(a.get('content'), str)]
    scorer = RelevanceScorer(use_bert=False)  # set True if you installed sentence-transformers
    scorer.index(texts)
    nlp_results = scorer.score(req.keywords or [], top_k=30)

    # Timeline events (naive extraction)
    events = []
    for a in artifacts:
        if a['type'] == 'sqlite':
            # look for numeric timestamps in exported rows
            for table, rows in a.get('tables', {}).items():
                for row in rows:
                    for v in row:
                        if isinstance(v, (int, float)) and 1_000_000_000 < v < 4_000_000_000:
                            events.append({'timestamp': int(v), 'description': f"{table} row in {a['path']}"})
                            break
        elif a['type'] == 'text' and isinstance(a.get('content'), str):
            import re
            matches = re.findall(r'20\d{2}[-/]\d{2}[-/]\d{2}[ T]\d{2}:\d{2}:\d{2}', a['content'])
            for m in matches:
                try:
                    ts = datetime.fromisoformat(m.replace(' ', 'T')).timestamp()
                    events.append({'timestamp': int(ts), 'description': f"text event in {a['path']}"})
                except Exception:
                    pass

    timeline_clusters = cluster_timestamps(events, eps_seconds=3600, min_samples=2)

    # Memory scanning
    mem_results = []
    if req.yara_rule_path:
        for a in artifacts:
            if a['type'] == 'memory_dump':
                mem_results.append(scan_memory(a['path']))

    # Behavioral anomaly (very simple demo)
    anomaly = None
    try:
        df_events = pd.DataFrame(events)
        if not df_events.empty:
            # For demo, we'll add a generic event_type column
            df_events['event_type'] = df_events.get('event_type', 'generic')
            df_events['app_name'] = df_events.get('app_name', None)
            model = BehaviorModel()
            # Dummy training on synthetic benign data (replace with proper dataset)
            Xtrain = []
            for i in range(100):
                Xtrain.append([10, 0, 0, 0, 3])
            model.train(np.array(Xtrain))
            feat = model.featurize(df_events)
            anomaly = model.predict_anomaly(feat)
    except Exception as e:
        anomaly = {"error": str(e)}

    report = {
        'timestamp_utc': datetime.utcnow().isoformat() + 'Z',
        'source_path': src,
        'artifact_count': len(artifacts),
        'nlp': nlp_results,
        'timeline_clusters_count': len(timeline_clusters),
        'timeline_clusters': timeline_clusters,
        'memory_scan': mem_results,
        'anomaly': anomaly
    }

    saved_path = save_report(report)
    report['report_file'] = saved_path
    return report
