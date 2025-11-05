#!/usr/bin/env python3
"""
search_all_terms.py — Integrated Version
----------------------------------------
Compatible with:
 - indexer_part2.db schema
 - crawler.py output (Unit 7)
 - search engine in Unit 5

Features:
 - Works with Posting(Term, DocId, termfreq)
 - Uses cosine similarity (TF-IDF)
 - Returns top 20 ranked documents
 - Prints start/end times, total docs, and query summary
"""

import sqlite3
import math
import re
import time

DB_PATH = "indexer_part2.db"
TOKEN_RE = re.compile(r'\w+')

def tokenize(text):
    """Convert input string into lowercase tokens."""
    return [t.lower() for t in TOKEN_RE.findall(text)]

def fetch_total_documents(cur):
    """Return total number of indexed documents."""
    cur.execute("SELECT COUNT(*) FROM DocumentDictionary")
    row = cur.fetchone()
    return row[0] if row else 0

def get_postings_for_term(cur, term):
    """Fetch term frequency info for a given term."""
    # Document frequency
    cur.execute("SELECT COUNT(DISTINCT DocId) FROM Posting WHERE Term = ?", (term,))
    row = cur.fetchone()
    df = row[0] if row else 0

    # All postings
    cur.execute("SELECT DocId, termfreq FROM Posting WHERE Term = ?", (term,))
    postings = cur.fetchall()
    return [(docid, tf, df) for (docid, tf) in postings]

def get_docname(cur, docid):
    """Fetch document name by DocId."""
    cur.execute("SELECT DocumentName FROM DocumentDictionary WHERE DocId = ?", (docid,))
    r = cur.fetchone()
    return r[0] if r else None

def main():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    query_line = input("Enter search terms: ").strip()
    if not query_line:
        print("No query entered. Exiting.")
        return

    start_time = time.localtime()
    print(f"Start Time: {start_time.tm_hour:02}:{start_time.tm_min:02}")

    query_tokens = tokenize(query_line)
    if not query_tokens:
        print("No valid tokens found.")
        return

    N = fetch_total_documents(cur)
    if N == 0:
        print("No documents in the collection.")
        return

    term_postings = {}
    term_docid_sets = []
    missing_terms = []

    for t in query_tokens:
        postings = get_postings_for_term(cur, t)
        if not postings:
            missing_terms.append(t)
            continue
        term_postings[t] = postings
        term_docid_sets.append(set(p[0] for p in postings))

    if missing_terms:
        print(f"Note: Terms not found in index: {missing_terms}")

    if not term_docid_sets:
        print("No matching documents found.")
        return

    candidate_docs = set.intersection(*term_docid_sets)
    print(f"\nDocuments containing all terms: {len(candidate_docs)}")

    if not candidate_docs:
        print("No document contains all query terms.")
        return

    # Query vector (TF-IDF)
    q_tf = {t: query_tokens.count(t) for t in query_tokens}
    q_tfidf = {}
    for t in query_tokens:
        postings = term_postings.get(t, [])
        df_t = postings[0][2] if postings else 1
        idf = math.log10(N / df_t) if df_t > 0 else 0.0
        q_tfidf[t] = q_tf[t] * idf

    q_len = math.sqrt(sum(w ** 2 for w in q_tfidf.values()))
    if q_len == 0:
        print("Query vector length is zero. Exiting.")
        return

    results = []
    for docid in candidate_docs:
        dot = 0.0
        doc_len_sq = 0.0
        for t, q_weight in q_tfidf.items():
            postings = term_postings.get(t, [])
            tfidf_d = 0.0
            for (d, tf, df) in postings:
                if d == docid:
                    idf = math.log10(N / df) if df > 0 else 0.0
                    tfidf_d = tf * idf
                    break
            dot += q_weight * tfidf_d
            doc_len_sq += tfidf_d ** 2
        doc_len = math.sqrt(doc_len_sq)
        cosine = dot / (q_len * doc_len) if doc_len > 0 else 0.0
        results.append((docid, cosine))

    results.sort(key=lambda x: x[1], reverse=True)

    print("\nTop 20 Search Results (Cosine Similarity):")
    for rank, (docid, score) in enumerate(results[:20], start=1):
        dname = get_docname(cur, docid)
        print(f"{rank:2d}. DocId={docid:<5}  Score={score:.6f}  File={dname}")

    end_time = time.localtime()
    print(f"\nEnd Time: {end_time.tm_hour:02}:{end_time.tm_min:02}")
    conn.close()

if __name__ == "__main__":
    main()
