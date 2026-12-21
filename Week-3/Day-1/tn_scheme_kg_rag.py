"""TN Government Schemes -> Knowledge Graph RAG chatbot.

Run:  python tn_scheme_kg_rag.py

The script runs top to bottom. Each step saves a JSON file, and if that file
already exists the step is skipped. Delete the file to run that step again.
"""
import html
import json
import os
import re
import time
from collections import Counter
from urllib.parse import urljoin

import networkx as nx
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI
from neo4j import GraphDatabase
from pydantic import BaseModel

# --------------------------------------------------
# 1. LOAD CONFIGURATION
# --------------------------------------------------
load_dotenv()

LIST_URL = "https://www.tn.gov.in/scheme_list.php?dep_id=Mg=="
DOCS_FILE = "schemes_docs.json"
ENTITIES_FILE = "extracted_entities.json"

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"),
    auth=(os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD")),
)


def save_json(data, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------
# 2. DOCUMENT LOADER
#    Scheme web pages -> LangChain Documents
# --------------------------------------------------
def get_page(url):
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    return BeautifulSoup(response.text, "html.parser")


def load_documents():
    # 2a. Find every scheme link on the list page
    list_page = get_page(LIST_URL)
    links = {}
    for a in list_page.find_all("a", href=True):
        url = urljoin(LIST_URL, a["href"])
        if "scheme_details.php" in url:
            links[url] = html.unescape(a.get_text(strip=True))
    print(f"Found {len(links)} schemes")

    # 2b. Open each scheme page and keep its text
    documents = []
    for url, name in links.items():
        print("  loading:", name)
        text = get_page(url).get_text("\n")
        text = re.sub(r"\n\s*\n+", "\n", text)  # remove empty lines
        documents.append(Document(page_content=text, metadata={"source": url, "scheme_name": name}))
        time.sleep(0.5)  # be polite to the server

    # 2c. Clean: lines found on more than half the pages are menus/header/footer.
    #     Remove them from the top and bottom (labels in the middle stay).
    counts = Counter(line.strip() for d in documents for line in set(d.page_content.splitlines()))
    template = {line for line, n in counts.items() if n > len(documents) / 2}
    for d in documents:
        lines = [l.strip() for l in d.page_content.splitlines() if l.strip()]
        while lines and lines[0] in template:
            lines.pop(0)
        while lines and lines[-1] in template:
            lines.pop()
        d.page_content = "\n".join(lines)

    return documents


if os.path.exists(DOCS_FILE):
    print(f"Step 2: using saved {DOCS_FILE}")
    documents = [Document(**d) for d in load_json(DOCS_FILE)]
else:
    documents = load_documents()
    save_json([d.model_dump(include={"page_content", "metadata"}) for d in documents], DOCS_FILE)

print(f"{len(documents)} documents. First one:\n{documents[0].page_content[:500]}\n")


# --------------------------------------------------
# 3. ENTITY EXTRACTION
#    The LLM fills in this form for every scheme.
#    str fields       -> properties of the Scheme node
#    list[str] fields -> entities (own nodes, linked in the next step)
# --------------------------------------------------
class Scheme(BaseModel):
    scheme_name: str
    funding_pattern: str | None   # e.g. "Rs.300 per farmer for 2 days"
    sponsored_by: str | None      # e.g. "State Government"
    beneficiaries: list[str]      # e.g. ["Farmers", "Women Farmers"]
    benefit_types: list[str]      # e.g. ["Subsidy", "Training"]
    eligibility: list[str]        # e.g. ["Small And Marginal Farmers"]
    districts: list[str]          # e.g. ["Erode", "Salem"]
    apply_at: list[str]           # e.g. ["Agricultural Officer (Block Level)"]


PROMPT = """Extract the scheme details from this Tamil Nadu government scheme page.
Only use facts written on the page; use null or [] when something is missing.
Write list items in short Title Case words and use the same name for the same
thing every time (e.g. always "Farmers", never "farmer").

{page}"""

if os.path.exists(ENTITIES_FILE):
    print(f"Step 3: using saved {ENTITIES_FILE}")
    schemes = load_json(ENTITIES_FILE)
else:
    extractor = llm.with_structured_output(Scheme)  # LLM must answer as a Scheme object
    schemes = []
    for d in documents:
        print("  extracting:", d.metadata["scheme_name"])
        scheme = extractor.invoke(PROMPT.format(page=d.page_content))
        schemes.append(scheme.model_dump() | {"source": d.metadata["source"]})
    save_json(schemes, ENTITIES_FILE)

print("Example extraction:")
print(json.dumps(schemes[0], indent=2, ensure_ascii=False))

# --------------------------------------------------
# 4. RELATIONSHIP MAPPING
#    Turn each extraction into triples: (Scheme) -[RELATIONSHIP]-> (Entity)
# --------------------------------------------------
# extraction field -> (node label, relationship type)
RELATIONS = {
    "sponsored_by":  ("Sponsor", "SPONSORED_BY"),
    "beneficiaries": ("Beneficiary", "FOR_BENEFICIARY"),
    "benefit_types": ("BenefitType", "GIVES_BENEFIT"),
    "districts":     ("District", "AVAILABLE_IN"),
    "apply_at":      ("Office", "APPLY_AT"),
}
# "eligibility" is NOT here: its items are long sentences unique to one scheme,
# so they are stored as a property of the Scheme instead of as shared nodes.


def clean_name(text):
    """Same thing -> same text, so it becomes ONE node ("grants" == "Grants")."""
    text = html.unescape(html.unescape(text))  # the site escapes "&" twice
    text = re.sub(r"\s+", " ", text).strip().rstrip(".")
    text = re.sub(r"^The ", "", text, flags=re.IGNORECASE)
    # Capitalise each word but keep acronyms like "SC/ST" or "UYEGP" as they are
    return " ".join(word[:1].upper() + word[1:] for word in text.split())


triples = []  # (scheme name, relationship, entity label, entity name)
for s in schemes:
    scheme_name = clean_name(s["scheme_name"])
    for field, (label, relationship) in RELATIONS.items():
        values = s[field] if isinstance(s[field], list) else [s[field]]
        for value in values:
            if value:
                triples.append((scheme_name, relationship, label, clean_name(value)))

print(f"\n{len(triples)} relationships mapped. First 5:")
for t in triples[:5]:
    print(f"  ({t[0]}) -[{t[1]}]-> ({t[2]}: {t[3]})")


# --------------------------------------------------
# 5. GRAPH STORE
# --------------------------------------------------

# 5a. NetworkX: an in-memory graph in Python. Good for quick checks,
#     no database needed, but it is gone when the script ends.
G = nx.DiGraph()
for scheme_name, relationship, label, entity in triples:
    G.add_node(scheme_name, label="Scheme")
    G.add_node(entity, label=label)
    G.add_edge(scheme_name, entity, relationship=relationship)

print(f"\nNetworkX graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
# in_degree = how many schemes point at an entity
popular = sorted(
    (n for n, d in G.nodes(data=True) if d["label"] != "Scheme"),
    key=G.in_degree, reverse=True,
)[:5]
print("Most connected entities:")
for n in popular:
    print(f"  {n} ({G.nodes[n]['label']}): {G.in_degree(n)} schemes")

# 5b. Neo4j: the same graph saved in a real database (Aura).
#     MERGE = create it only if it doesn't exist, so rerunning is safe.

with driver.session() as session:
    # One Scheme node per name
    session.run("CREATE CONSTRAINT scheme_name IF NOT EXISTS FOR (s:Scheme) REQUIRE s.name IS UNIQUE")

    # Scheme nodes with their own properties
    session.run(
        """
        UNWIND $rows AS row
        MERGE (s:Scheme {name: row.name})
        SET s.funding_pattern = row.funding_pattern,
            s.eligibility = row.eligibility,
            s.source = row.source
        """,
        rows=[
            {
                "name": clean_name(s["scheme_name"]),
                "funding_pattern": s["funding_pattern"],
                "eligibility": s["eligibility"],
                "source": s["source"],
            }
            for s in schemes
        ],
    )

    # Entity nodes + relationships, one query per relationship type
    # (Cypher can't take a label or relationship type as a $parameter)
    for label, relationship in RELATIONS.values():
        rows = [{"scheme": t[0], "entity": t[3]} for t in triples if t[1] == relationship]
        session.run(
            f"""
            UNWIND $rows AS row
            MATCH (s:Scheme {{name: row.scheme}})
            MERGE (e:{label} {{name: row.entity}})
            MERGE (s)-[:{relationship}]->(e)
            """,
            rows=rows,
        )

    counts = session.run(
        "MATCH (s:Scheme)-[r]->(e) RETURN type(r) AS rel, count(*) AS n ORDER BY n DESC"
    )
    print("\nSaved in Neo4j:")
    for record in counts:
        print(f"  {record['rel']}: {record['n']}")

# --------------------------------------------------
# 6. GRAPH QUERY
#    6a. Question -> LLM writes a Cypher query
#    6b. Neo4j runs it -> rows
#    6c. LLM answers using only those rows
# --------------------------------------------------
SCHEMA = """
(:Scheme {name, funding_pattern, eligibility (list of text), source (url)})
(:Scheme)-[:SPONSORED_BY]->(:Sponsor {name})
(:Scheme)-[:FOR_BENEFICIARY]->(:Beneficiary {name})
(:Scheme)-[:GIVES_BENEFIT]->(:BenefitType {name})
(:Scheme)-[:AVAILABLE_IN]->(:District {name})
(:Scheme)-[:APPLY_AT]->(:Office {name})
"""

# Fix 2: tell the LLM which values really exist in the graph, so it knows
# "Micro Enterprises" is a Beneficiary and not a BenefitType.
with driver.session() as session:
    values = session.run("""
        MATCH (n) WHERE n:Sponsor OR n:Beneficiary OR n:BenefitType OR n:District
        RETURN labels(n)[0] AS label, collect(n.name) AS names
    """).data()
KNOWN_VALUES = "\n".join(f"{v['label']}: {', '.join(v['names'])}" for v in values)

CYPHER_PROMPT = """You write Neo4j Cypher queries for a graph of Tamil Nadu government schemes.

Graph schema:
{schema}

Values that exist in the graph (pick the right label for the user's words):
{known_values}

Rules:
- Match names loosely, because users type them differently:
  WHERE toLower(d.name) CONTAINS "erode"
- Return the name you filtered on too, so the answer can mention it.
- One row per scheme: use collect() for lists such as offices.
- For schemes, return s.name, s.funding_pattern, s.eligibility, s.source.
- Only read data (MATCH ... RETURN). Return only the query, no explanation.

Examples:
Question: Which schemes are available in Salem?
Cypher: MATCH (s:Scheme)-[:AVAILABLE_IN]->(d:District)
WHERE toLower(d.name) CONTAINS "salem"
RETURN d.name AS district, s.name, s.funding_pattern, s.eligibility, s.source

Question: Which schemes give training to women farmers?
Cypher: MATCH (b:Beneficiary)<-[:FOR_BENEFICIARY]-(s:Scheme)-[:GIVES_BENEFIT]->(t:BenefitType)
WHERE toLower(b.name) CONTAINS "women" AND toLower(t.name) CONTAINS "training"
RETURN b.name AS beneficiary, t.name AS benefit, s.name, s.funding_pattern, s.eligibility, s.source

Question: Where do I apply for the generator subsidy?
Cypher: MATCH (s:Scheme)-[:APPLY_AT]->(o:Office)
WHERE toLower(s.name) CONTAINS "generator"
RETURN s.name, collect(o.name) AS apply_at, s.source

Question: {question}
Cypher:"""

# Fix 1: say clearly that the rows ARE the answer to the question.
ANSWER_PROMPT = """You help people find Tamil Nadu government schemes.
The database rows below were fetched specifically for this question, so
every row is a match. Answer using ONLY these rows: list each scheme with its
amount and include its source link. If there are no rows, say you couldn't
find a matching scheme.

Question: {question}
Database rows: {rows}
Answer:"""


def generate_cypher(question):
    response = llm.invoke(CYPHER_PROMPT.format(schema=SCHEMA, known_values=KNOWN_VALUES, question=question))
    # LLMs sometimes wrap code in ```cypher fences; remove them
    return response.content.replace("```cypher", "").replace("```", "").strip()


def run_cypher(cypher):
    # execute_read = read-only transaction: Neo4j refuses any write the LLM
    # might generate (CREATE, DELETE...), so the LLM can't damage your data
    with driver.session() as session:
        return session.execute_read(lambda tx: tx.run(cypher).data()[:20])


def answer_question(question):
    cypher = generate_cypher(question)               # 6a
    rows = run_cypher(cypher)                        # 6b
    answer = llm.invoke(ANSWER_PROMPT.format(question=question, rows=rows)).content  # 6c
    return answer, cypher, rows


# --------------------------------------------------
# 7. TERMINAL CHATBOT
# --------------------------------------------------
SHOW_CYPHER = True  # False = hide the generated Cypher

print("\n" + "=" * 60)
print("Tamil Nadu Schemes Chatbot (Knowledge Graph RAG)")
print("Try: Which schemes are available in Erode?")
print("Type 'exit' to quit.")
print("=" * 60)

while True:
    question = input("\nYou: ").strip()
    if not question:
        continue
    if question.lower() in ("exit", "quit", "bye"):
        print("Bot: Goodbye!")
        break

    try:
        answer, cypher, rows = answer_question(question)
        if SHOW_CYPHER:
            print(f"\n[Cypher] {' '.join(cypher.split())}")
            print(f"[Rows from Neo4j] {len(rows)}")
        print(f"\nBot: {answer}")
    except Exception as error:  # e.g. the LLM wrote invalid Cypher
        print(f"\nBot: Sorry, I couldn't answer that ({error.__class__.__name__}). Try rephrasing.")

driver.close()
