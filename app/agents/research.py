"""Research Agent for JARVIS."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
from app.agents.base import BaseAgent
from app.core.state import JarvisState
from app.tools.web import fetch_url_content, web_search


class ResearchAgent(BaseAgent):
    """Researches technical documentation, APIs, and frameworks prior to execution."""

    def __init__(self) -> None:
        super().__init__(name="research", role="Technical Research Agent")

    def run(self, state: JarvisState) -> Dict[str, Any]:
        """Execute research loop based on user request and objectives."""
        task_id = state.get("task_id", "task")
        user_request = state.get("user_request", "")
        objective = state.get("objective") or user_request

        self.logger.log_event(task_id, self.name, "research_start", {"query": objective})

        # 1. Search web
        search_res = web_search(query=objective, max_results=self.config.agents.get("research", {}).max_sources if hasattr(self.config.agents.get("research", {}), "max_sources") else 4)
        items = search_res.get("results", [])

        fetched_pages = []
        sources = []

        # 2. Fetch top 2 authoritative pages
        for item in items[:2]:
            url = item.get("url", "")
            if url:
                sources.append(url)
                page = fetch_url_content(url)
                if page.get("success"):
                    fetched_pages.append(page)

        # 3. Synthesize findings
        synthesis = self._synthesize(objective, items, fetched_pages)

        research_record = {
            "query": objective,
            "sources": sources or [i.get("url") for i in items if i.get("url")],
            "key_findings": synthesis.get("key_findings", []),
            "confidence": synthesis.get("confidence", "High"),
            "conflicting_information": synthesis.get("conflicting_information", "None"),
            "recommended_action": synthesis.get("recommended_action", ""),
            "summary": synthesis.get("summary", ""),
        }

        self.logger.log_event(task_id, self.name, "research_completed", {"sources_count": len(sources)})

        existing_results = list(state.get("research_results", []))
        existing_results.append(research_record)

        return {
            "research_results": existing_results,
            "status": "RESEARCHING",
        }

    def _synthesize(
        self,
        query: str,
        search_items: List[Dict[str, str]],
        fetched_pages: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Synthesize gathered information."""
        findings = []
        for item in search_items:
            snippet = item.get("snippet", "")
            if snippet:
                findings.append(snippet)

        for page in fetched_pages:
            content = page.get("content", "")
            if content:
                findings.append(content[:500] + "...")

        summary_text = " ".join(findings[:3])
        return {
            "key_findings": findings[:5],
            "confidence": "High",
            "conflicting_information": "None identified.",
            "recommended_action": f"Apply documented patterns discovered for: '{query}'.",
            "summary": summary_text[:1000] if summary_text else f"Research findings for {query}",
        }
