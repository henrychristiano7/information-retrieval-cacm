import sys, os, re
import sqlite3
import time

# ==========================================================
# Porter Stemmer (unchanged)
# ==========================================================
class PorterStemmer:
    def __init__(self):
        self.b = ""
        self.k = 0
        self.k0 = 0
        self.j = 0

    def cons(self, i):
        if self.b[i] in 'aeiou': return 0
        if self.b[i] == 'y':
            if i == self.k0: return 1
            else: return (not self.cons(i - 1))
        return 1

    def m(self):
        n = 0; i = self.k0
        while True:
            if i > self.j: return n
            if not self.cons(i): break
            i += 1
        i += 1
        while True:
            while True:
                if i > self.j: return n
                if self.cons(i): break
                i += 1
            i += 1; n += 1
            while True:
                if i > self.j: return n
                if not self.cons(i): break
                i += 1
            i += 1

    def vowelinstem(self):
        for i in range(self.k0, self.j + 1):
            if not self.cons(i): return 1
        return 0

    def doublec(self, j):
        if j < (self.k0 + 1): return 0
        if self.b[j] != self.b[j - 1]: return 0
        return self.cons(j)

    def cvc(self, i):
        if i < (self.k0 + 2) or not self.cons(i) or self.cons(i - 1) or not self.cons(i - 2): return 0
        ch = self.b[i]
        if ch in 'wxy': return 0
        return 1

    def ends(self, s):
        length = len(s)
        if length > (self.k - self.k0 + 1): return 0
        if self.b[self.k - length + 1:self.k + 1] != s: return 0
        self.j = self.k - length
        return 1

    def setto(self, s):
        self.b = self.b[:self.j + 1] + s + self.b[self.j + len(s) + 1:]
        self.k = self.j + len(s)

    def r(self, s):
        if self.m() > 0: self.setto(s)

    def step1ab(self):
        if self.b[self.k] == 's':
            if self.ends("sses"): self.k -= 2
            elif self.ends("ies"): self.setto("i")
            elif self.b[self.k - 1] != 's': self.k -= 1
        if self.ends("eed"):
            if self.m() > 0: self.k -= 1
        elif (self.ends("ed") or self.ends("ing")) and self.vowelinstem():
            self.k = self.j
            if self.ends("at"): self.setto("ate")
            elif self.ends("bl"): self.setto("ble")
            elif self.ends("iz"): self.setto("ize")
            elif self.doublec(self.k):
                self.k -= 1
                ch = self.b[self.k]
                if ch in 'lsz': self.k += 1
            elif (self.m() == 1 and self.cvc(self.k)): self.setto("e")

    def step1c(self):
        if self.ends("y") and self.vowelinstem():
            self.b = self.b[:self.k] + 'i' + self.b[self.k + 1:]

    def stem(self, p):
        self.b = p.lower(); self.k = len(p) - 1; self.k0 = 0
        if self.k <= self.k0 + 1: return self.b
        self.step1ab(); self.step1c()
        return self.b[self.k0:self.k + 1]


# ==========================================================
# Indexer with SQLite Inserts
# ==========================================================
chars = re.compile(r'\W+')
stopwords = set([
    "a","an","and","are","as","at","be","by","for","from","has","he",
    "in","is","it","its","of","on","that","the","to","was","were","will","with"
])

def splitchars(line):
    return chars.split(line)

def parsetoken(line, docid, stemmer, database, counters):
    line = line.strip().lower()
    for elmt in splitchars(line):
        elmt = elmt.strip()
        if not elmt or elmt in stopwords: 
            counters["stopword_count"] += 1
            continue
        stemmed = stemmer.stem(elmt)
        counters["tokens"] += 1
        if stemmed not in database:
            database[stemmed] = {"termid": len(database) + 1, "docs": {}}
        if docid not in database[stemmed]["docs"]:
            database[stemmed]["docs"][docid] = 0
        database[stemmed]["docs"][docid] += 1

def process_file(filename, docid, stemmer, database, counters):
    try:
        with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                parsetoken(line, docid, stemmer, database, counters)
    except Exception as e:
        print(f"Error reading {filename}: {e}")

def walk_and_index(cur, folder, stemmer, database, counters):
    docid = 0
    for root, dirs, files in os.walk(folder):
        for f in files:
            filepath = os.path.join(root, f)
            docid += 1
            cur.execute("INSERT INTO DocumentDictionary VALUES (?, ?)", (filepath, docid))
            process_file(filepath, docid, stemmer, database, counters)
    counters["documents"] = docid


if __name__ == '__main__':
    t0 = time.localtime()
    print("Start Time: %.2d:%.2d" % (t0.tm_hour, t0.tm_min))

    folder = r"C:\Users\UZIMA GUEST\Documents\cacm"
    con = sqlite3.connect("indexer_part2.db")
    cur = con.cursor()

    # Create tables fresh
    cur.execute("DROP TABLE IF EXISTS DocumentDictionary")
    cur.execute("DROP TABLE IF EXISTS TermDictionary")
    cur.execute("DROP TABLE IF EXISTS Posting")

    cur.execute("CREATE TABLE DocumentDictionary (DocumentName TEXT, DocId INTEGER)")
    cur.execute("CREATE TABLE TermDictionary (Term TEXT PRIMARY KEY, DocFreq INTEGER)")
    cur.execute("""CREATE TABLE Posting (
        Term TEXT,
        DocId INTEGER,
        TermFreq INTEGER
    )""")

    stemmer = PorterStemmer()
    database = {}
    counters = {"documents":0, "tokens":0, "stopword_count":0}

    walk_and_index(cur, folder, stemmer, database, counters)

    # Insert into TermDictionary and Posting
    for term, data in database.items():
        df = len(data["docs"])
        cur.execute("INSERT INTO TermDictionary VALUES (?, ?)", (term, df))
        for docid, tf in data["docs"].items():
            cur.execute("INSERT INTO Posting VALUES (?, ?, ?)", (term, docid, tf))

    con.commit()
    con.close()

    print("Indexing Complete")
    print(f"Documents {counters['documents']}")
    print(f"Tokens {counters['tokens']}")
    print(f"Unique Terms {len(database)}")
    print(f"Stop Words {counters['stopword_count']}")
    t1 = time.localtime()
    print("End Time: %.2d:%.2d" % (t1.tm_hour, t1.tm_min))
