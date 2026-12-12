"""Tests for deterministic agent planning (no provider key required)."""
from a_jent.agent_runtime import TaskPlanner

def test_discovery_route():
    plan = TaskPlanner().plan("Discover entry-level Python jobs")
    assert plan["agent"] == "discovery"
    assert plan["requires_confirmation"] is True

def test_resume_route():
    assert TaskPlanner().plan("Review my resume skills")["agent"] == "resume"

def test_matching_route():
    assert TaskPlanner().plan("Score my fit for this role")["agent"] == "matching"

def test_explanation_route():
    assert TaskPlanner().plan("Explain why this job matches")["agent"] == "explanation"

def test_general_chat_route():
    plan = TaskPlanner().plan("What can A-JENT do?")
    assert plan["agent"] == "orchestrator"
    assert plan["requires_confirmation"] is False
