---
name: Example Website Audit Pipeline
benchmark_score: 3/3
---

## Input
A website URL and the audit objective.

## Skill chain
1. Load skill: website-intelligence - gather site structure and supporting evidence
2. Load skill: seo-audit - review crawlability, metadata, and search issues
3. Load skill: accessibility-audit - identify UX and compliance risks
4. Load skill: copy-editing - flag unclear messaging and conversion friction

## Object dependencies
- config_[your_workspace] (brand standards + contact info)
- concept_[your_audit_framework] (review criteria and scoring rules)

## Output
A structured audit document with findings, priorities, and recommended next steps saved to your audit directory.

## Usage
python run.py query "website audit" -> surfaces this pipeline
Agent reads this file before reviewing a site or producing audit deliverables.
