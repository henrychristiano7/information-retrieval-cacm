import sys, os, re
import sqlite3
import time

# the database is a simple dictionary
database = {}

# regex for tokenizing
chars = re.compile(r'\W+')

# counters
tokens = 0
documents = 0
terms = 0


# Term object for dictionary
class Term:
    termid = 0
    termfreq = 0
    docs = 0
    docids = {}


# split on non-word characters
def splitchars(line):
    return chars.split(line)


# tokenize and process terms
def parsetoken(line, docid):
    global tokens, terms

    line = line.replace('\t', ' ').strip()
    l = splitchars(line)

    for elmt in l:
        elmt = elmt.replace('\n', '').lower().strip()
        if elmt == "":
            continue
        tokens += 1
        if elmt not in database.keys():
            terms += 1
            database[elmt] = Term()
            database[elmt].termid = terms
            database[elmt].docids = {}
            database[elmt].docs = 0

        if docid not in database[elmt].docids.keys():
            database[elmt].docs += 1
            database[elmt].docids[docid] = 0

        database[elmt].docids[docid] += 1
        database[elmt].termfreq += 1

    return l


# process a single file
def process(filename, docid):
    try:
        with open(filename, 'r', encoding="utf-8", errors="ignore") as file:
            for l in file.readlines():
                parsetoken(l, docid)
    except IOError:
        print("Error in file %s" % filename)
        return False
    return True


# walk through corpus directory
def walkdir(cur, dirname):
    global documents
    for root, dirs, files in os.walk(dirname):
        for f in files:
            documents += 1
            filepath = os.path.join(root, f)
            cur.execute("insert into DocumentDictionary values (?, ?)", (filepath, documents))
            process(filepath, documents)
    return True


# main program
if __name__ == '__main__':
    t2 = time.localtime()
    print("Start Time: %.2d:%.2d" % (t2.tm_hour, t2.tm_min))

    # 🔹 Your CACM corpus path
    folder = r"C:\Users\UZIMA GUEST\Documents\cacm"

    # Create SQLite DB
    con = sqlite3.connect("indexer_part2.db")
    con.isolation_level = None
    cur = con.cursor()

    # Create DocumentDictionary table
    cur.execute("drop table if exists DocumentDictionary")
    cur.execute("create table if not exists DocumentDictionary (DocumentName text, DocId int)")

    # Run indexer
    walkdir(cur, folder)

    # Write documents.dat
    cur.execute("select * from DocumentDictionary")
    docs = cur.fetchall()
    with open("documents.dat", "w", encoding="utf-8") as dfile:
        for row in docs:
            dfile.write(f"{row[1]}\t{row[0]}\n")

    # Write terms.dat
    with open("terms.dat", "w", encoding="utf-8") as tfile:
        sorted_terms = sorted(database.keys())
        for term in sorted_terms:
            tfile.write(f"{database[term].termid}\t{term}\n")

    # Commit & close DB
    con.commit()
    con.close()

    # Print stats
    print("Indexing Complete")
    print("Documents %i" % documents)
    print("Tokens %i" % tokens)
    print("Unique Terms %i" % terms)
    t2 = time.localtime()
    print("End Time: %.2d:%.2d" % (t2.tm_hour, t2.tm_min))
