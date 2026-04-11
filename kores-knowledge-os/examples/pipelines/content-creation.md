---
name: Example Content Creation Pipeline
benchmark_score: 3/3
---

## Input
A content goal, target audience, and preferred channel.

## Skill chain
1. Load skill: content-strategy - define the angle and audience
2. Load skill: copywriting - draft the asset in the right format
3. Load skill: avoid-ai-writing - improve tone and make the copy feel human
4. Load skill: distribution-planning - map the publishing workflow

## Object dependencies
- config_[your_workspace] (brand voice + contact details)
- concept_[your_positioning] (offer, audience, and messaging rules)

## Output
A publication-ready draft plus a short distribution plan saved to your content directory.

## Usage
python run.py query "content creation" -> surfaces this pipeline
Agent reads this file before writing campaign or editorial content.
