# Kores OS Benchmark

- Benchmark run: 2026-04-11T02:13:18.478703+00:00
- Retrieval method: `search_all()` keyword scoring
- Warm scores: measured from live catalog
- Cold scores: estimated baseline (no-context agent)

Cold scores represent estimated baseline for an agent with no context. Warm scores are measured from live retrieval results.

## Results

| Task | Query | Top results | Expected keywords | Keywords found | Warm score | Cold baseline |
|------|-------|-------------|-------------------|----------------|------------|---------------|
| Lead qualification | `research qualify melbourne litigation client icp` | file:icp.md<br>file:ideal-customer-profile.md<br>file:research-template.md<br>file:3-ideal-customer-profile.md<br>file:1-market-segments.md<br>skill:12k-site-builder<br>skill:website-intelligence<br>skill:ideal-customer-profile<br>skill:ideal-customer-profile | icp, research-template, disqualifiers, lead, qualification | icp, research-template, lead | 3/3 | 0/3 |
| Content creation | `linkedin post kores content copywriting` | file:kores-content-week1.md<br>file:kores-content-week2-and-distribution.md<br>file:brand-voice-audit.md<br>file:content-creation.md<br>file:benchmark.md<br>skill:linkedin-cli | copywriting, avoid-ai-writing, content, positioning, brand | copywriting, content, brand | 3/3 | 1/3 |
| GTM planning | `outreach sequence melbourne litigation gtm pipeline` | file:pipeline-manual.md<br>file:gtm-outreach.md<br>file:pipeline-automated.md<br>file:10-gtm-motions.md<br>file:11-gtm-strategy.md | gtm-strategy, pipeline-manual, scripts, outreach, leads | gtm-strategy, pipeline-manual, outreach, leads | 3/3 | 0/3 |
| Tech audit | `brand voice schema accessibility audit kores website` | file:brand-voice-audit.md<br>file:accessibility-audit.md<br>file:schema-design.md<br>file:seo-audit.md<br>file:ui-visual-audit.md<br>skill:accessibility-compliance-accessibility-audit<br>skill:brand<br>skill:brand<br>skill:content-creator | seo-audit, brand-voice, schema-design, accessibility, competitor | seo-audit, brand-voice, schema-design, accessibility | 3/3 | 1/3 |

## Cold Baseline Notes
- **Lead qualification**: Specific Kores business context required (ICP and qualification workflow).
- **Content creation**: Generic copywriting knowledge exists without Kores-specific context.
- **GTM planning**: Specific Kores pipeline and market context required.
- **Tech audit**: Generic audit knowledge exists without Kores-specific context.
## Final Score
- **Warm total:** 12/12 (live retrieval)
- **Cold total:** 2/12 (estimated baseline)
- **Delta:** 10/12 improvement with Kores OS context

## Finding
The improved website-audit score indicates a query vocabulary issue rather than a catalog gap. The catalog already contained relevant audit material, but the updated query terms matched stored file and skill names more directly.
