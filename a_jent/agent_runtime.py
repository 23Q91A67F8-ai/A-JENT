"""Controlled hybrid-agent runtime for A-JENT.

The LLM plans and explains; deterministic Python services own data access and
side effects. No job application is ever submitted automatically.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from a_jent.llm_client import LlamaClient, LLMError

@dataclass
class AgentResult:
    agent: str
    answer: str
    data: dict[str, Any]

class TaskPlanner:
    ROUTES = {
        "discover": ("discovery", ("find", "discover", "search", "jobs", "internship", "vacanc")),
        "resume": ("resume", ("resume", "cv", "skills", "experience")),
        "match": ("matching", ("match", "suitable", "fit", "score", "rank")),
        "explain": ("explanation", ("explain", "why", "reason", "improve")),
    }
    def plan(self, message: str) -> dict:
        text = message.lower()
        for task, (agent, words) in self.ROUTES.items():
            if any(word in text for word in words):
                return {"task": task, "agent": agent, "requires_confirmation": task == "discover"}
        return {"task": "chat", "agent": "orchestrator", "requires_confirmation": False}

class AgentRouter:
    def __init__(self):
        self.client = LlamaClient()
        self.planner = TaskPlanner()

    def run(self, message: str, context: dict | None = None) -> AgentResult:
        plan = self.planner.plan(message)
        context = context or {}
        specialist_guidance = {
            "discovery": "Discovery Agent: help formulate role, location, seniority, and source filters. Do not claim a search ran or list live vacancies unless actual job records are supplied in context.",
            "resume": "Resume Agent: help interpret resume structure, skills, experience, and gaps. Do not claim to have parsed a resume unless extracted resume text is supplied in context.",
            "matching": "Matching Agent: explain job-fit criteria and ranking methodology. Never invent a similarity score; use only scores supplied in context.",
            "explanation": "Explanation Agent: explain why a supplied job matches or does not match and give evidence-based improvement suggestions.",
            "orchestrator": "Orchestrator: answer general A-JENT questions and coordinate the specialist route.",
        }
        system = (
            "You are A-JENT, an assistant for job discovery and resume-to-job fit. "
            "Use only supplied context as facts. Never invent live job listings, scores, "
            "resume contents, or completed actions. Explain uncertainty. Never submit "
            "applications, send messages, or modify a user's profile without explicit confirmation. "
            "Keep advice practical and concise. " + specialist_guidance[plan["agent"]]
        )
        if self.client.configured:
            answer = self.client.chat([
                {"role": "system", "content": system},
                {"role": "user", "content": message + "\n\nAvailable context: " + str(context)[:12000]},
            ])
        else:
            answer = (
                "The agent workflow is ready, but the hosted Llama 3.3 provider is not configured. "
                "Set LLAMA_API_BASE_URL and LLAMA_API_KEY to enable AI responses. "
                "The request was routed to the " + plan["agent"] + " agent."
            )
        return AgentResult(plan["agent"], answer, {"plan": plan, "llm_configured": self.client.configured})

router = AgentRouter()
