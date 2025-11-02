# cli/run_triage.py
import argparse
import json
from app.agents.generic_agent import GenericAgent
from app.modules.nlp_relevance import RelevanceScorer
from app.modules.memory_scan import MemoryScanner
from app.modules.timeline import cluster_timestamps
from app.modules.anomaly import BehaviorModel
import pandas as pd
from datetime import datetime
import os

def run_local(source_path, keywords, yara_rule):
    agent = GenericAgent(source_path)
    artifacts = agent.extract()
    texts = [a for a in artifacts if a.get('content') and isinstance(a.get('content'), str)]
    scorer = RelevanceScorer(use_bert=False)
    scorer.index(texts)
    nlp_results = scorer.score(keywords or [], top_k=20)

    # timeline (naive)
    events = []
    for a in artifacts:
        if a['type'] == 'sqlite':
            for table, rows in a.get('tables', {}).items():
                for row in rows:
                    for v in row:
                        if isinstance(v, (int, float)) and 1_000_000_000 < v < 4_000_000_000:
                            events.append({'timestamp': int(v), 'description': f"{table} row in {a['path']}"})
                            break
        elif a['type'] == 'text':
            import re
            matches = re.findall(r'20\d{2}[-/]\d{2}[-/]\d{2}[ T]\d{2}:\d{2}:\d{2}', a['content'])
            for m in matches:
                try:
                    ts = datetime.fromisoformat(m.replace(' ', 'T')).timestamp()
                    events.append({'timestamp': int(ts), 'description': f"text event in {a['path']}"})
                except Exception:
                    pass

    timeline_clusters = cluster_timestamps(events, eps_seconds=3600, min_samples=2)

    mem_results = []
    if yara_rule:
        scanner = MemoryScanner(yara_rule_path=yara_rule)
        for a in artifacts:
            if a['type'] == 'memory_dump':
                mem_results.append(scanner.scan_file(a['path']))

    # anomaly (simple)
    anomaly = None
    try:
        df_events = pd.DataFrame(events)
        if not df_events.empty:
            df_events['event_type'] = df_events.get('event_type', 'generic')
            model = BehaviorModel()
            Xtrain = []
            for i in range(50):
                Xtrain.append([10,0,0,0,3])
            model.train(Xtrain)
            feat = model.featurize(df_events)
            anomaly = model.predict_anomaly(feat)
    except Exception as e:
        anomaly = {"error": str(e)}

    out = {
        'artifact_count': len(artifacts),
        'nlp': nlp_results,
        'timeline_clusters': timeline_clusters,
        'memory_scan': mem_results,
        'anomaly': anomaly
    }
    print(json.dumps(out, indent=2))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", required=True, help="Path to artifact directory")
    p.add_argument("--keywords", nargs="*", default=[], help="Keywords for NLP relevance scoring")
    p.add_argument("--yara", default=None, help="Path to YARA rules file (optional)")
    args = p.parse_args()
    run_local(args.source, args.keywords, args.yara)
