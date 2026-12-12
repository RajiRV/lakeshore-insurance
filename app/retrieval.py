"""Policy wordings -> clause chunks -> embeddings -> Chroma. One chunk per clause so citations point at a real clause ID."""
from __future__ import annotations
import re, pathlib, shutil
from dataclasses import dataclass, field
from .config import get_settings, DATA, ROOT

COLLECTION = "policies"
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"     # free, local, 384 dimensions
MAX_WORDS = 280          # about 400 tokens: split longer clauses, with overlap
OVERLAP = 40

# Sections that explain or illustrate (examples, FAQs, glossary, plain-language guides) vs. sections that are the operative wording.
SUPPORT_SECTIONS = {"9", "11", "12", "16", "17", "18", "19"}

@dataclass
class Chunk:
    id: str; clause_id: str; title: str; text: str; product: str; section: str; kind: str; part: int = 0
    def embed_text(self): return f"{self.clause_id} {self.title}. {self.text}"
    def meta(self): return {"clause_id": self.clause_id, "title": self.title, "product": self.product, "section": self.section, "kind": self.kind, "part": self.part}

_HDR = re.compile(r"^### ((?:AUTO|HOME|FLOOD)-([\w]+)\.[\w.]*) (.+)$")
def load_markdown(path: pathlib.Path) -> list[dict]:
    """Parse '### CLAUSE-ID Title' blocks. Handles markdown tables inside a clause."""
    out, cur = [], None
    for line in path.read_text().splitlines():
        m = _HDR.match(line)
        if m:
            if cur: out.append(cur)
            cid = m.group(1); sec = cid.split("-", 1)[1].split(".")[0]
            cur = {"clause_id": cid, "title": m.group(3), "section": sec, "body": [], "product": cid.split("-")[0]}
        elif line.startswith("## ") and cur: out.append(cur); cur = None
        elif cur is not None: cur["body"].append(line)
    if cur: out.append(cur)
    for c in out: c["text"] = "\n".join(c["body"]).strip()
    return out

def chunk_by_clause(clauses: list[dict]) -> list[Chunk]:
    chunks = []
    for c in clauses:
        kind = "support" if c["section"] in SUPPORT_SECTIONS else "operative"
        words = c["text"].split()
        if len(words) <= MAX_WORDS:
            chunks.append(Chunk(f"{c['clause_id']}#0", c["clause_id"], c["title"], c["text"], c["product"], c["section"], kind))
        else:
            i, part = 0, 0
            while i < len(words):
                chunks.append(Chunk(f"{c['clause_id']}#{part}", c["clause_id"], c["title"], " ".join(words[i:i + MAX_WORDS]), c["product"], c["section"], kind, part))
                i += MAX_WORDS - OVERLAP; part += 1
    return chunks

def load_policy_chunks(policy_dir: pathlib.Path | None = None, include_flood: bool = False) -> list[Chunk]:
    d = policy_dir or (DATA / "policies")
    files = sorted(d.glob("*.md"))
    if include_flood: files.append(DATA / "capstone" / "flood_endorsement.md")
    return chunk_by_clause([c for f in files for c in load_markdown(f)])

_embedder = None
def embedder():
    global _embedder
    if _embedder is None:
        from sentence_transformers import SentenceTransformer
        _embedder = SentenceTransformer(EMBED_MODEL)
    return _embedder

def embed(texts: list[str]) -> list[list[float]]:
    return embedder().encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()

def _client(path: str | None = None):
    import chromadb
    return chromadb.PersistentClient(path=path or get_settings().chroma_path)

def build_index(chunks: list[Chunk] | None = None, chroma_path: str | None = None, reset: bool = True) -> int:
    chunks = chunks or load_policy_chunks()
    cl = _client(chroma_path)
    if reset:
        try: cl.delete_collection(COLLECTION)
        except Exception: pass
    col = cl.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
    B = 64
    for i in range(0, len(chunks), B):
        b = chunks[i:i + B]
        col.add(ids=[c.id for c in b], documents=[c.text for c in b], metadatas=[c.meta() for c in b], embeddings=embed([c.embed_text() for c in b]))
    return col.count()

def index_exists(chroma_path: str | None = None) -> bool:
    try: return _client(chroma_path).get_collection(COLLECTION).count() > 0
    except Exception: return False

def ensure_index(chroma_path: str | None = None, prebuilt: pathlib.Path | None = None, auto_copy_prebuilt: bool = False) -> str:
    """Drive logic from the outline: use the saved index if it exists; else offer the prebuilt backup; else build it."""
    path = chroma_path or get_settings().chroma_path
    if index_exists(path): return "loaded existing index"
    pre = prebuilt or (DATA / "prebuilt_chroma")
    if pre.exists() and any(pre.iterdir()) and auto_copy_prebuilt:
        shutil.copytree(pre, path, dirs_exist_ok=True)
        if index_exists(path): return "copied prebuilt backup index"
    n = build_index(chroma_path=path); return f"built new index ({n} chunks)"

@dataclass
class Hit:
    clause_id: str; title: str; text: str; product: str; section: str; kind: str; score: float
    def as_context(self): return f"[{self.clause_id}] {self.title}\n{self.text}"

_STOP = set("a an the is are was were be do does did i my me we our you your it its of to in on at for from by with and or not no if so as that this these those what when where how which who can could would should will about any there their they them than then also into over after before covered cover covers coverage coverages damage damaged policy claim loss".split())
def _kw(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in _STOP}

def query(q: str, k: int = 4, product: str | None = None, chroma_path: str | None = None, prefer_operative: bool = True, kind: str | None = None) -> list[Hit]:
    col = _client(chroma_path).get_collection(COLLECTION)
    conds = ([{"product": product}] if product else []) + ([{"kind": kind}] if kind else [])
    where = None if not conds else (conds[0] if len(conds) == 1 else {"$and": conds})
    n = min(k * 8, col.count())
    r = col.query(query_embeddings=embed([q]), n_results=n, where=where)
    hits, seen = [], set()
    for doc, meta, dist in zip(r["documents"][0], r["metadatas"][0], r["distances"][0]):
        sim = 1 - dist
        qk = _kw(q)
        if qk: sim += 0.25 * len(qk & _kw(doc + " " + meta["title"])) / len(qk)     # hybrid: a little keyword overlap helps long list-style clauses
        if prefer_operative and meta["kind"] == "operative": sim += 0.08     # examples and FAQs repeat clauses; cite the operative one
        hits.append(Hit(meta["clause_id"], meta["title"], doc, meta["product"], meta["section"], meta["kind"], sim))
    hits.sort(key=lambda h: -h.score)
    # Reference expansion: examples and FAQs say "(AUTO-2.2)". If one ranks well, bring the clause it cites along.
    extra = []
    for h in hits[:k]:
        if h.kind != "support": continue
        for ref in dict.fromkeys(re.findall(r"\b((?:AUTO|HOME)-\d+\.\d+)\b", h.text)):
            if ref.split("-")[0] != h.product: continue
            same = [x for x in hits + extra if x.clause_id == ref]
            if same:                                   # already retrieved lower down: lift it next to the example that cites it
                for x in same: x.score = max(x.score, h.score - 0.01)
                continue
            got = col.get(ids=[f"{ref}#0"])
            if got["ids"]:
                m = got["metadatas"][0]
                extra.append(Hit(m["clause_id"], m["title"], got["documents"][0], m["product"], m["section"], m["kind"], h.score - 0.01))
    hits = sorted(hits + extra, key=lambda h: -h.score)
    out = []
    for h in hits:                     # one hit per clause id
        if h.clause_id in seen: continue
        seen.add(h.clause_id); out.append(h)
        if len(out) == k: break
    return out


def exclusion_clauses(product: str, chroma_path: str | None = None) -> list[Hit]:
    """The 'always check' list: the core coverages (what property and which causes are covered), every exclusion for the product (section 4),
    plus the water, lapse, vacancy and sub-limit clauses that decide many claims. Included in EVERY coverage prompt so that a similarity search can never 'miss' the exclusion that applies."""
    col = _client(chroma_path).get_collection(COLLECTION)
    ids = {"AUTO": ["AUTO-2.1", "AUTO-2.2", "AUTO-2.3", "AUTO-2.4", "AUTO-3.1", "AUTO-6.1", "AUTO-0.2", "AUTO-2.9"],
           "HOME": ["HOME-1.1", "HOME-1.2", "HOME-1.3", "HOME-1.4", "HOME-3.1", "HOME-3.2", "HOME-3.3", "HOME-3.4", "HOME-3.7", "HOME-3.8", "HOME-6.1", "HOME-6.10", "HOME-2.1", "HOME-5.2"]}[product]
    sec4 = col.get(where={"$and": [{"product": product}, {"section": "4"}]})
    out = []
    docs = list(zip(sec4["documents"], sec4["metadatas"]))
    got = col.get(ids=[f"{i}#0" for i in ids])
    docs += list(zip(got["documents"], got["metadatas"]))
    for doc, m in docs:
        out.append(Hit(m["clause_id"], m["title"], doc, m["product"], m["section"], m["kind"], 0.0))
    out.sort(key=lambda h: [int(x) if x.isdigit() else 0 for x in re.split(r"[-.]", h.clause_id)[1:]])
    return out
