---
name: Example GTM Outreach Pipeline
benchmark_score: 3/3
---

## Input
A target segment, offer summary, and outreach objective.

## Skill chain
1. Load skill: market-research - clarify segment demand and constraints
2. Load skill: gtm-strategy - shape the motion and channel mix
3. Load skill: cold-email - draft the first-touch outreach
4. Load skill: follow-up-sequences - build the follow-up logic

## Object dependencies
- config_[your_workspace] (brand, offer, and sender details)
- concept_[your_gtm_motion] (channel strategy and qualification rules)

## Output
An outreach plan with initial messaging, follow-ups, and handoff notes saved to your pipeline directory.

## Usage
python run.py query "gtm outreach" -> surfaces this pipeline
Agent reads this file before building outbound campaigns.
