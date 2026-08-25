---
name: web-research
purpose: Comprehensive technical research using official documentation and verified sources.
when_to_use:
  - research
  - find documentation
  - how to implement
  - latest recommendations
  - API integration
tools_required:
  - web_search
  - fetch_url_content
  - extract_text
constraints:
  - Prioritize official documentation (e.g. docs.python.org, react.dev, fastapi.tiangolo.com).
  - Cross-check critical claims with at least 2 independent sources.
  - Distinguish stable versions from beta/deprecated APIs.
expected_output: Structured synthesis with source URLs, actionable recommendations, and code snippets.
---

# Web Research Skill Guide

## Objectives
1. Identify primary and authoritative documentation for the technical topic.
2. Filter out hallucinated or outdated stack overflow answers.
3. Formulate clear code patterns, configuration examples, and security caveats.

## Procedure
1. Execute search query with precise keywords (e.g., `FastAPI OAuth2 JWT official documentation 2026`).
2. Fetch top 3 official documentation pages and read their body.
3. Extract necessary signatures, configuration parameters, and deprecation notes.
4. Output structured synthesis with direct links.
