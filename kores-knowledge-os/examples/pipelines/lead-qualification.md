---
name: Example Lead Qualification Pipeline
benchmark_score: 3/3
---

## Input
A company name and brief description.

## Skill chain
1. Load skill: icp - check against your ICP criteria
2. Load skill: research-template - structure the research
3. Load skill: disqualifiers - check disqualification flags
4. Load skill: lead-research - identify data sources

## Object dependencies
- config_[your_workspace] (brand + contact info)
- concept_[your_icp] (qualification criteria)

## Output
A completed research document saved to your leads directory.

## Usage
python run.py query "lead qualification" -> surfaces this pipeline
Agent reads this file before any lead research task.
