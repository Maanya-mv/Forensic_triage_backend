# app/modules/nlp_relevance.py
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import joblib

# By default we will NOT load heavy BERT models. Keep semantic optional.
try:
    from sentence_transformers import SentenceTransformer
    BERT_AVAILABLE = True
except Exception:
    BERT_AVAILABLE = False

class RelevanceScorer:
    def __init__(self, use_bert=False):
        self.use_bert = use_bert and BERT_AVAILABLE
        self.tfidf = TfidfVectorizer(stop_words='english', max_features=20000)
        self.bert_model = SentenceTransformer('all-MiniLM-L6-v2') if self.use_bert else None
        self.corpus = []
        self.paths = []

    def index(self, artifacts):
        """Artifacts: list of dicts with 'path' and 'content' (string)"""
        self.corpus = []
        self.paths = []
        for a in artifacts:
            text = a.get('content') if isinstance(a, dict) else str(a)
            if not text:
                continue
            text = str(text)[:200000]  # cap
            self.corpus.append(text)
            self.paths.append(a.get('path'))
        if len(self.corpus) == 0:
            self.tfidf_matrix = None
            return
        self.tfidf_matrix = self.tfidf.fit_transform(self.corpus)
        if self.use_bert:
            self.embeddings = self.bert_model.encode(self.corpus, show_progress_bar=False)

    def score(self, query_keywords, top_k=20, weight_tfidf=0.7):
        if not self.corpus:
            return []
        q = " ".join(query_keywords) if isinstance(query_keywords, (list,tuple)) else str(query_keywords)
        tfidf_q = self.tfidf.transform([q])
        tfidf_scores = cosine_similarity(tfidf_q, self.tfidf_matrix).flatten()
        sem_scores = np.zeros_like(tfidf_scores)
        if self.use_bert:
            q_emb = self.bert_model.encode([q])[0]
            sem_scores = cosine_similarity([q_emb], self.embeddings).flatten()
        combined = weight_tfidf * tfidf_scores + (1 - weight_tfidf) * sem_scores
        idx = np.argsort(-combined)[:top_k]
        results = []
        for i in idx:
            results.append({
                'path': self.paths[i],
                'combined_score': float(combined[i]),
                'tfidf_score': float(tfidf_scores[i]),
                'semantic_score': float(sem_scores[i]) if self.use_bert else None
            })
        return results

    def save(self, path):
        joblib.dump({'tfidf': self.tfidf, 'paths': self.paths, 'corpus': self.corpus}, path)

    def load(self, path):
        d = joblib.load(path)
        self.tfidf = d['tfidf']
        self.paths = d['paths']
        self.corpus = d['corpus']
