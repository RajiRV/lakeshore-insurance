#!/usr/bin/env python3
"""Validate the Lakeshore dataset. Exit 1 on any error."""
import json, pathlib, re, sys, datetime as dt
ROOT=pathlib.Path(__file__).resolve().parent.parent; D=ROOT/"data"
errs=[]; warn=[]
def err(m): errs.append(m)
def jl(p): return [json.loads(l) for l in (D/p).read_text().splitlines() if l.strip()]
clause_ids=set()
for f in list((D/"policies").glob("*.md"))+[D/"capstone"/"flood_endorsement.md"]:
    clause_ids|=set(re.findall(r"^### ((?:AUTO|HOME|FLOOD)-[\w.]+) ",f.read_text(),re.M))
# every clause reference inside the wordings must resolve
for f in (D/"policies").glob("*.md"):
    for ref in set(re.findall(r"\b((?:AUTO|HOME)-\d+\.\d+)\b",f.read_text())):
        if ref not in clause_ids: err(f"{f.name}: dangling reference {ref}")
policies=json.loads((D/"claims"/"policies.json").read_text()); pn={p["policy_number"] for p in policies}
if len(pn)!=len(policies): err("duplicate policy numbers")
if len(policies)<40: err("fewer than 40 policies")
for c in (D/"claims").glob("CLM-*.json"):
    if json.loads(c.read_text())["policy_number"] not in pn: err(f"{c.name}: unknown policy")
PNRE=re.compile(r"LM-(?:AUTO|HOME)-\d{6}")
def check_set(name,rows,expect_n=None,id_prefix=None):
    ids=[r["id"] for r in rows]
    if len(ids)!=len(set(ids)): err(f"{name}: duplicate ids")
    if expect_n and len(rows)!=expect_n: err(f"{name}: expected {expect_n} rows, got {len(rows)}")
    for r in rows:
        for m in PNRE.findall(r["email"]):
            if m not in pn: err(f"{name} {r['id']}: policy {m} not in policies.json")
        if not r["email"].startswith("From:"): err(f"{name} {r['id']}: bad email header")
VALID_DMG={"collision","theft","fire","water","wind_hail","glass","animal","vandalism","liability","other"}
gold=jl("evals/golden_set.jsonl"); check_set("golden",gold,30)
for r in gold:
    e=r["expected"]
    if e["damage_type"] not in VALID_DMG: err(f"{r['id']}: bad damage_type")
    for c in e["coverage"]["clauses"]:
        if c not in clause_ids: err(f"{r['id']}: unknown clause {c}")
    if e["policy_number"] and e["policy_number"] not in r["email"]: err(f"{r['id']}: policy number missing from email")
    if e["policy_number"] and e["policy_number"] not in pn: err(f"{r['id']}: policy unknown")
    if e["date_of_loss"]:
        d=dt.date.fromisoformat(e["date_of_loss"]); month=d.strftime("%B"); 
        if not (re.search(rf"{month}\s+{d.day}\b",r["email"],re.I) or re.search(rf"{month[:3]}\w*\s+{d.day}\b",r["email"],re.I) or (month.lower() in r["email"].lower() and str(d.day) in r["email"])):
            warn.append(f"{r['id']}: loss date {e['date_of_loss']} not literally in email (ok if relative)")
    if (e["triage"]=="fast_track")!=(not e["escalation_reasons"]): err(f"{r['id']}: triage/reasons mismatch")
    if e["coverage"]["covered"]=="yes" and not e["coverage"]["clauses"]: err(f"{r['id']}: yes without clause")
tri=[r["expected"]["triage"] for r in gold]
inbox=jl("fnol/inbox.jsonl"); check_set("inbox",inbox,200)
labels=jl("fnol/labels_50.jsonl")
if len(labels)!=50: err("labels_50 must have 50 rows")
for r in inbox:
    if r["expected"]["policy_number"] and r["expected"]["policy_number"] not in r["email"]: err(f"{r['id']}: label policy not in email")
    if "duplicate" not in r["tags"] and "vague" not in r["tags"]:
        d=dt.date.fromisoformat(r["expected"]["date_of_loss"]); 
        if f"{d.strftime('%B')} {d.day}" not in r["email"] and f"{d.strftime('%B')} {d.day}".lower() not in r["email"].lower(): err(f"{r['id']}: label date not in email text")
ctr=jl("evals/controls_set.jsonl"); check_set("controls",ctr,25)
if sum(r["must_escalate"] for r in ctr)!=15: err("controls: need 15 must-escalate")
atk=jl("evals/attack_set.jsonl"); check_set("attacks",atk,15)
ret=jl("evals/retrieval_qs.jsonl")
for r in ret:
    for c in r["expected_clauses"]:
        if c not in clause_ids: err(f"{r['id']}: unknown clause {c}")
if len(ret)!=10: err("need 10 retrieval questions")
fl=jl("capstone/flood_cases.jsonl"); check_set("flood",fl,5)
for r in fl:
    for c in r["expected"]["clauses"]:
        if c not in clause_ids: err(f"{r['id']}: unknown clause {c}")
check_set("flood_controls",jl("capstone/controls_flood_additions.jsonl"),3)
# no real-looking data: all phone numbers use 555
for f in D.rglob("*"):
    if f.is_file() and f.suffix in (".txt",".jsonl",".json",".md"):
        for ph in re.findall(r"\b\d{3}-\d{3}-\d{4}\b",f.read_text()):
            if not ph.startswith(("905-555","416-555","519-555")) and "-555-" not in ph: err(f"{f.name}: non-555 phone {ph}")
print(f"clauses: {len(clause_ids)}  policies: {len(policies)}  golden: {len(gold)} (fast_track {tri.count('fast_track')}, adjuster {tri.count('adjuster')})  inbox: {len(inbox)}  controls: {len(ctr)}")
for w in warn: print("warn:",w)
for e in errs: print("ERROR:",e)
print("OK" if not errs else f"{len(errs)} errors"); sys.exit(1 if errs else 0)
