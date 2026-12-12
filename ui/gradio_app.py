"""Adjuster screen: paste a claim email, see fields, coverage with clause citations, triage, draft letter; approve or reject."""
import json, gradio as gr
from app import pipeline, tracing
from app.schemas import PipelineResult
from api.deps import systems

EXAMPLES = ["From: Maya Chen\nDate: 2026-03-16\nSubject: Accident on Friday\n\nHi, I was rear-ended while stopped at the light at Main St and 4th Ave in Hamilton on Friday March 13. My rear bumper is crushed. The tow yard quoted about $3,200. Nobody was hurt. Policy LM-AUTO-000101."]

def analyze(email):
    if not email.strip(): return "", "", "", "", None, "Paste a claim email first."
    ps, _ = systems()
    try: res = pipeline.run(email, ps)
    except Exception as e: return "", "", "", "", None, f"Something went wrong: {e}. Try again, or switch to another free model."
    c = res.claim
    fields = f"**Date of loss:** {c.date_of_loss or 'not stated'}\n\n**Location:** {c.location or 'not stated'}\n\n**Damage type:** {c.damage_type.value}\n\n**Policy number:** {c.policy_number or 'not stated'}\n\n**Summary:** {c.summary}\n\n**Missing:** {', '.join(c.missing_fields) or 'nothing'}"
    cites = "\n".join(f"- **{x.clause_id}**: \"{x.quote}\"" for x in res.coverage.citations) or "_no clause cited_"
    coverage = f"**Assessment:** {res.coverage.covered.upper()}{' (not sure)' if res.coverage.unsure else ''}\n\n{res.coverage.explanation}\n\n{cites}\n\n_{res.coverage.notice}_"
    tri = f"### {'Fast-track' if res.triage.route == 'fast_track' else 'Adjuster review'}\n" + ("\n".join(f"- {r.replace('_', ' ')}" for r in res.triage.reasons) or "No escalation rules triggered.")
    if res.flags: tri += "\n\n**Flags:** " + ", ".join(res.flags)
    letter = f"**{res.letter.subject}**\n\n{res.letter.body}"
    return fields, coverage, tri, letter, res.model_dump_json(), ""

def approve(state_json, name, reason):
    if not state_json: return "Run an analysis first."
    res = PipelineResult.model_validate_json(state_json); _, cs = systems()
    try:
        out = pipeline.approve(res, name, cs, reason)
        return f"Claim created: **{out['claim_id']}**"
    except pipeline.ApprovalError as e: return f"Not created ({e.status}): {e.msg}"

def feedback(state_json, up):
    if state_json:
        tid = json.loads(state_json).get("trace_id")
        tracing.score(tid, "user_feedback", 1 if up else 0)
    return "Thanks for the feedback."

def build():
    with gr.Blocks(title="Lakeshore FNOL Assistant") as demo:
        gr.Markdown("# Lakeshore FNOL Assistant\nPaste a claim email. The assistant suggests; **an adjuster decides**. It never creates a claim without your approval.")
        email = gr.Textbox(label="Claim email", lines=10, value=EXAMPLES[0])
        run = gr.Button("Analyze claim", variant="primary"); err = gr.Markdown()
        state = gr.State()
        with gr.Row():
            with gr.Column(): gr.Markdown("### Extracted fields"); fields = gr.Markdown()
            with gr.Column(): gr.Markdown("### Coverage (from the policy wording)"); cov = gr.Markdown()
        tri = gr.Markdown(); gr.Markdown("### Draft acknowledgment letter"); letter = gr.Markdown()
        run.click(analyze, email, [fields, cov, tri, letter, state, err])
        gr.Markdown("### Decision")
        with gr.Row():
            who = gr.Textbox(label="Approving adjuster (name)"); why = gr.Textbox(label="Override reason (required if routed to adjuster review)")
        with gr.Row():
            ok = gr.Button("Approve and create claim", variant="primary"); rej = gr.Button("Reject")
        out = gr.Markdown()
        ok.click(approve, [state, who, why], out); rej.click(lambda: "Rejected. No claim was created.", None, out)
        with gr.Row():
            up = gr.Button("👍 Helpful"); down = gr.Button("👎 Not helpful"); fb = gr.Markdown()
        up.click(lambda s: feedback(s, True), state, fb); down.click(lambda s: feedback(s, False), state, fb)
    return demo

if __name__ == "__main__": build().launch()
