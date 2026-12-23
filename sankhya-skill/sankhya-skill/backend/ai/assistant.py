"""
AI-powered virtual learning assistant.

Retrieval-augmented, and grounded in *this* official's own data - their gaps, their
recommended path, their enrolments - so the answer to "what should I do next?" is
specific rather than generic.

With no LLM configured it runs an intent classifier plus templated natural-language
generation over the retrieved facts. With an LLM configured the same retrieved context
is handed to the model, so the assistant never answers from model memory alone: every
statement it makes about courses, competencies or the learner is retrieved first. That
is the guard against hallucinated course names, which would be fatal in a government
training system.
"""

from __future__ import annotations

import re

from ..data.competencies import COMPETENCIES, COMPETENCY_BY_ID, DOMAINS
from ..data.courses import COURSE_BY_ID
from ..data.roles import ROLE_BY_ID
from . import llm
from .embeddings import get_index

INTENTS = {
    "recommend": ["what should i learn", "recommend", "suggest", "next course", "what next",
                  "learning path", "which course", "start with", "study plan"],
    "gap": ["skill gap", "gaps", "weak", "weakness", "improve", "behind", "shortfall",
            "where do i stand", "assessment result"],
    "promotion": ["promotion", "promoted", "next role", "career", "progress to", "eligible",
                  "advance", "grow"],
    "course_info": ["tell me about", "what is the course", "details of", "duration",
                    "how long", "syllabus", "content of"],
    "search": ["find", "search", "courses on", "courses about", "training on", "any course"],
    "concept": ["what is", "explain", "define", "meaning of", "difference between"],
    "progress": ["my progress", "how am i doing", "completed", "learning hours", "status"],
    "platform": ["how do i", "how to use", "where can i", "help", "what can you do"],
}


def classify(message: str) -> str:
    m = (message or "").lower().strip()
    best, best_hits = "general", 0
    for intent, cues in INTENTS.items():
        hits = sum(1 for c in cues if c in m)
        if hits > best_hits:
            best, best_hits = intent, hits
    if best_hits == 0:
        if m.startswith(("what is", "what are", "explain", "define")):
            return "concept"
        if "?" in m and any(w in m for w in ("course", "training", "programme", "learn")):
            return "search"
    return best


def _fmt_course(c, extra=""):
    return (f"**{c['title']}** ({c['source_label']}, {c['level']}, "
            f"{c['duration_hours']} h, {c['modality']}){extra}")


class Assistant:
    def __init__(self, index=None):
        self.index = index or get_index()

    # ---------------------------------------------------------------- retrieval
    def retrieve(self, message, context):
        """Gather the facts an answer may need. Returns a dict of grounded evidence."""
        facts = {}
        comp_scores = self.index.competency_scores(message)
        top_comps = sorted(comp_scores.items(), key=lambda kv: -kv[1])[:3]
        facts["competencies"] = [
            {"id": cid, **{k: COMPETENCY_BY_ID[cid][k] for k in ("name", "domain", "description")},
             "similarity": round(s, 3)}
            for cid, s in top_comps if s > 0.08
        ]
        facts["courses"] = [
            {"id": cid, "similarity": round(s, 3), **{
                k: COURSE_BY_ID[cid][k] for k in
                ("title", "level", "duration_hours", "modality", "source_label",
                 "description", "url")}}
            for cid, s in self.index.search_courses(message, top_k=4) if s > 0.06
        ]
        facts["learner"] = {
            "name": context.get("name"),
            "role": context.get("role_name"),
            "department": context.get("department"),
            "role_readiness": context.get("role_readiness"),
            "top_gaps": context.get("top_gaps", [])[:5],
            "path": context.get("path_courses", [])[:5],
            "next_roles": context.get("next_roles", []),
            "promotion_readiness": context.get("promotion_readiness"),
            "completed": context.get("completed_count", 0),
            "learning_hours": context.get("learning_hours", 0),
        }
        return facts

    # ------------------------------------------------------------------- answer
    def answer(self, message, context):
        intent = classify(message)
        facts = self.retrieve(message, context)

        if llm.available():
            try:
                return {
                    "reply": self._llm_answer(message, intent, facts),
                    "intent": intent,
                    "engine": f"llm:{llm.provider()}",
                    "sources": self._sources(facts),
                }
            except Exception:
                pass  # fall through to the local generator

        return {
            "reply": self._local_answer(message, intent, facts),
            "intent": intent,
            "engine": "local-retrieval",
            "sources": self._sources(facts),
        }

    def _sources(self, facts):
        return ([{"type": "course", "id": c["id"], "title": c["title"], "url": c["url"]}
                 for c in facts["courses"][:3]]
                + [{"type": "competency", "id": c["id"], "title": c["name"]}
                   for c in facts["competencies"][:2]])

    # -------------------------------------------------------------- LLM grounding
    def _llm_answer(self, message, intent, facts):
        import json
        system = (
            "You are the learning assistant inside an AI Skill Intelligence Platform for "
            "officials of India's Official Statistical System (MoSPI/NSO). Answer ONLY from "
            "the RETRIEVED CONTEXT provided. Never invent a course name, course id or "
            "statistic. If the context does not contain the answer, say so and suggest what "
            "the officer could search for instead. Be concise (under 160 words), practical, "
            "and address the officer respectfully."
        )
        prompt = (f"RETRIEVED CONTEXT (JSON):\n{json.dumps(facts, indent=1)[:6000]}\n\n"
                  f"DETECTED INTENT: {intent}\n\nOFFICER'S QUESTION: {message}")
        return llm.complete(prompt, system=system, max_tokens=420, temperature=0.35).strip()

    # ------------------------------------------------------- local NLG by intent
    def _local_answer(self, message, intent, facts):
        L = facts["learner"]
        name = (L.get("name") or "").split(" ")[0]
        hello = f"{name}, " if name else ""

        if intent == "recommend":
            path = L.get("path")
            if path:
                lines = [f"{hello}based on your competency profile as "
                         f"**{L.get('role')}**, start here:"]
                for i, p in enumerate(path[:3], 1):
                    c = COURSE_BY_ID.get(p.get("course_id"))
                    if c:
                        lines.append(f"{i}. {_fmt_course(c)} — {p.get('reason', '')}")
                lines.append("Your full sequenced pathway is on the **Learning Path** tab, "
                             "ordered Foundation → Intermediate → Advanced.")
                return "\n\n".join(lines)
            return (f"{hello}complete your competency profile first (Profile tab) and I will "
                    f"generate a sequenced pathway from the iGOT Karmayogi catalogue and the "
                    f"NSSTA TPAC calendar.")

        if intent == "gap":
            gaps = L.get("top_gaps") or []
            if not gaps:
                return f"{hello}I do not have a gap analysis yet — run it from the Dashboard."
            lines = [f"{hello}your role readiness is **{L.get('role_readiness')}%**. "
                     f"The gaps costing you the most:"]
            for g in gaps[:4]:
                lines.append(f"- **{g['competency']}** — you are at {g['current_level']}, "
                             f"the role expects {g['target_level']} "
                             f"({g['severity']} priority)")
            lines.append("Each of these is already reflected in the ordering of your "
                         "learning path.")
            return "\n".join(lines)

        if intent == "promotion":
            nxt = L.get("next_roles") or []
            if not nxt:
                return (f"{hello}you are at the top of the modelled career ladder for this "
                        f"cadre, so the platform optimises for breadth and emerging "
                        f"technology competencies instead.")
            target = nxt[0]["name"]
            pr = L.get("promotion_readiness")
            msg = [f"{hello}for progression to **{target}** you are currently "
                   f"**{pr}% ready** against that role's competency profile."]
            gaps = [g for g in (L.get("top_gaps") or []) if g.get("future_gap", 0) > 0][:3]
            if gaps:
                msg.append("The competencies that move that number most:")
                for g in gaps:
                    msg.append(f"- {g['competency']} (needs level "
                               f"{g.get('future_target_level', g['target_level'])})")
            return "\n".join(msg)

        if intent == "progress":
            return (f"{hello}you have completed **{L.get('completed', 0)} courses** and logged "
                    f"**{L.get('learning_hours', 0)} learning hours**. Role readiness is "
                    f"**{L.get('role_readiness')}%**. Completing your current pathway is "
                    f"projected to raise that — the exact figure is on the Learning Path tab.")

        if intent in ("search", "course_info", "concept", "general"):
            comps, courses = facts["competencies"], facts["courses"]
            parts = []
            if intent == "concept" and comps:
                c = comps[0]
                parts.append(f"**{c['name']}** ({DOMAINS[c['domain']]['name']}) — "
                             f"{c['description']}")
            if courses:
                parts.append("Relevant learning resources in the catalogue:")
                for c in courses[:3]:
                    parts.append(f"- {_fmt_course(c)}\n  {c['description'][:150]}…")
            if not parts:
                return (f"{hello}I could not find anything in the competency framework or the "
                        f"catalogue matching that. Try naming a competency (for example "
                        f"'small area estimation', 'DPDP Act', 'SDMX') or ask 'what should I "
                        f"learn next?'.")
            return "\n\n".join(parts)

        return (f"{hello}I can help with four things: your **skill gaps**, your **recommended "
                f"learning path**, **finding courses** on any topic, and your **promotion "
                f"readiness**. I can also generate a **quiz** from any document you upload — "
                f"that is on the Assessments tab.")


SUGGESTED_PROMPTS = [
    "What should I learn next?",
    "Where are my biggest skill gaps?",
    "Am I ready for promotion?",
    "Find courses on machine learning for statistics",
    "What is small area estimation?",
    "Show my learning progress",
]
