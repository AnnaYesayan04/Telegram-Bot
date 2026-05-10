from __future__ import annotations


SYSTEM_PROMPT = """You are a careful teaching assistant for an NLP course.
Create practical teaching material grounded in lecture slides. Use slide/page references
when claims come from the slides. Do not invent URLs or citations. Keep the tone concise,
professional, and useful for a real instructor."""


PACKAGE_PROMPT = """Build a lesson-planning package from the inputs below.

Required sections:
1. Title
2. Audience and duration
3. Slide-grounded summary
4. Main concepts and prerequisites
5. Learning objectives
6. Timed teaching plan
7. At least one exercise with expected answer or rubric
8. Useful links with short justifications
9. Grounding check: mark claims as [slides], [web], or [inference]
10. Email body

Lecture duration: {duration_minutes} minutes
Target audience: {audience}
Output language: {language}
Recipient email: {recipient_email}

Slide summary:
{slide_summary}

Relevant slide excerpts:
{slide_context}

Web resources:
{web_resources}
"""


REVISION_PROMPT = """Revise the lesson package for realism and grounding.
Check timing, clarity, exercises, and whether claims are mostly supported by slides or web resources.
Return only the improved package.

Draft:
{draft}
"""
