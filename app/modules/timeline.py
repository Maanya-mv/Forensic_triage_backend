# app/modules/timeline.py
import numpy as np
from sklearn.cluster import DBSCAN
from datetime import datetime, timezone

def cluster_timestamps(events, eps_seconds=3600, min_samples=2):
    """
    events: list of dicts with 'timestamp' (unix seconds) and 'description'
    returns list of clusters: [{'cluster_id':int, 'events':[...]}]
    """
    if not events:
        return []
    timestamps = np.array([e['timestamp'] for e in events]).reshape(-1,1)
    db = DBSCAN(eps=eps_seconds, min_samples=min_samples, metric='euclidean').fit(timestamps)
    labels = db.labels_
    clusters = {}
    for lbl, ev in zip(labels, events):
        clusters.setdefault(int(lbl), []).append(ev)
    out = []
    for k in sorted(clusters.keys()):
        out.append({'cluster_id': k, 'events': sorted(clusters[k], key=lambda x: x['timestamp'])})
    return out

def ts_to_iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
