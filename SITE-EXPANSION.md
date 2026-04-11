# Site Expansion Instructions
# Edit one file only: kores-knowledge-os/site/index.html
# Load skills: copywriting, avoid-ai-writing, frontend-design
# Make NO other changes to anything that already exists.

## STEP 1 — ADD CSS

Find this exact comment in the style block:
        /* Mobile */

Insert ALL of the following CSS immediately BEFORE that comment:

        /* LLM Section */
        .llm-section { padding: 120px 0; }
        .llm-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 32px; margin-top: 64px; }
        .llm-card { background: var(--surface); border: 1px solid rgba(139,175,158,0.1); border-radius: 12px; padding: 40px; }
        .llm-card-title { font-family: 'Instrument Serif', serif; font-size: 26px; color: var(--light); margin-bottom: 12px; }
        .llm-card-body { font-size: 15px; color: var(--highlight); line-height: 1.7; margin-bottom: 24px; }
        .llm-code { background: #111; border-radius: 8px; padding: 20px; font-family: monospace; font-size: 13px; color: var(--highlight); line-height: 1.8; overflow-x: auto; }
        .llm-code .c { color: rgba(139,175,158,0.4); }
        .llm-footer-note { text-align: center; font-size: 16px; color: var(--highlight); font-style: italic; margin-top: 48px; padding-top: 48px; border-top: 1px solid rgba(139,175,158,0.08); }

        /* Use Cases */
        .usecases-section { padding: 120px 0; background: #1a1a18; }
        .usecases-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-top: 64px; }
        .usecase-card { background: var(--surface); border: 1px solid rgba(139,175,158,0.1); border-radius: 12px; padding: 40px; opacity: 0; transform: translateY(20px); }
        .usecase-accent-line { width: 40px; height: 3px; background: var(--accent); border-radius: 2px; margin-bottom: 24px; }
        .usecase-title { font-family: 'Instrument Serif', serif; font-size: 24px; color: var(--light); margin-bottom: 16px; }
        .usecase-body { font-size: 15px; color: var(--highlight); line-height: 1.7; }

        /* CTA */
        .cta-section { padding: 140px 48px; text-align: center; border-top: 1px solid rgba(139,175,158,0.08); }
        .cta-inner { max-width: 640px; margin: 0 auto; }
        .cta-eyebrow { font-size: 11px; letter-spacing: 0.15em; text-transform: uppercase; color: var(--accent); margin-bottom: 24px; }
        .cta-headline { font-family: 'Instrument Serif', serif; font-size: clamp(40px, 6vw, 56px); color: var(--light); line-height: 1.1; margin-bottom: 24px; }
        .cta-body { font-size: 18px; color: var(--highlight); line-height: 1.7; margin-bottom: 40px; }
        .cta-buttons { display: flex; gap: 16px; justify-content: center; flex-wrap: wrap; }
        .cta-note { margin-top: 20px; font-size: 13px; color: rgba(139,175,158,0.4); }

        /* Positioning */
        .positioning-section { padding: 140px 48px; text-align: center; border-top: 1px solid rgba(139,175,158,0.05); }
        .positioning-line1 { font-size: 22px; color: var(--highlight); margin-bottom: 16px; opacity: 0; transform: translateY(20px); }
        .positioning-line2 { font-family: 'Instrument Serif', serif; font-size: clamp(52px, 8vw, 80px); color: var(--light); line-height: 1.05; margin-bottom: 40px; opacity: 0; transform: translateY(20px); }
        .positioning-line3 { font-size: 18px; color: var(--highlight); max-width: 540px; margin: 0 auto; line-height: 1.7; opacity: 0; transform: translateY(20px); }

        @media (max-width: 768px) {
          .llm-grid { grid-template-columns: 1fr; }
          .usecases-grid { grid-template-columns: 1fr; }
          .usecases-section { padding: 60px 0; }
          .cta-section { padding: 80px 24px; }
          .cta-buttons { flex-direction: column; align-items: center; }
          .positioning-section { padding: 80px 24px; }
          .positioning-line2 { font-size: 44px; }
        }


## STEP 2 — ADD HTML

Find this exact line in the body:
    <footer>

Insert ALL of the following HTML immediately BEFORE that line:

        <section class="llm-section">
          <div class="container">
            <div class="section-header">
              <div style="font-size:11px;letter-spacing:.15em;text-transform:uppercase;color:var(--accent);margin-bottom:16px;">Any model. Your data.</div>
              <h2>Runs on Ollama. Falls back to any API.</h2>
              <p>One environment variable separates local inference from cloud. The knowledge layer doesn't change when your provider does.</p>
            </div>
            <div class="llm-grid">
              <div class="llm-card">
                <div class="llm-card-title">Local — Ollama</div>
                <div class="llm-card-body">Your workspace data never leaves your machine. Run Llama 3.2, Qwen3, or Gemma 3 locally via Ollama. Zero API costs. Full privacy. Works offline.</div>
                <div class="llm-code"><span class="c"># Start local inference</span>
ollama serve
python run.py chat \
  "qualify Ashurst Melbourne as a client"
<span class="c"># loads ICP, research-template, disqualifiers</span>
<span class="c"># responds with real context, not generic output</span></div>
              </div>
              <div class="llm-card">
                <div class="llm-card-title">Cloud — Any API</div>
                <div class="llm-card-body">Point at Claude, GPT, or Gemini by changing one environment variable. Same context injection. Switch providers without touching your knowledge graph.</div>
                <div class="llm-code"><span class="c"># Switch to cloud provider</span>
export KORES_LLM_BASE_URL=\
  https://api.anthropic.com/v1
export KORES_LLM_MODEL=claude-sonnet-4-6
python run.py chat \
  "plan GTM outreach for litigation firms"
<span class="c"># same context injection. different model.</span></div>
              </div>
            </div>
            <div class="llm-footer-note">The knowledge layer is model-agnostic.<br>Your workspace structure doesn't change when your preferred model does.</div>
          </div>
        </section>

        <section class="usecases-section">
          <div class="container">
            <div class="section-header">
              <div style="font-size:11px;letter-spacing:.15em;text-transform:uppercase;color:var(--accent);margin-bottom:16px;">Real scenarios</div>
              <h2>Where Kores OS changes the outcome</h2>
              <p>Not theoretical. These are the four situations where starting without context costs you the most.</p>
            </div>
            <div class="usecases-grid">
              <div class="usecase-card">
                <div class="usecase-accent-line"></div>
                <div class="usecase-title">The developer with three AI tools</div>
                <div class="usecase-body">Every session you re-explain your stack to Claude, then to Cursor, then to ChatGPT. The same context block, written 200 times. Kores OS runs once and produces CLAUDE.md, .cursorrules, and llms.txt from your actual workspace. Every tool gets full context on load. You stop re-explaining.</div>
              </div>
              <div class="usecase-card">
                <div class="usecase-accent-line"></div>
                <div class="usecase-title">The agency managing multiple clients</div>
                <div class="usecase-body">Eight clients. Eight ICPs. Eight brand voices. One misloaded config and your agent writes the wrong brand voice to the wrong client. Kores OS keeps each client workspace separate. Bootstrap once per client. Agents load the right context automatically. No manual file loading before every task.</div>
              </div>
              <div class="usecase-card">
                <div class="usecase-accent-line"></div>
                <div class="usecase-title">The compliance-heavy business</div>
                <div class="usecase-body">Legal, healthcare, finance. Your documents cannot go to the cloud — GDPR, privilege, HIPAA. Kores OS runs entirely locally. Pair it with Ollama and a local model and your agents reason about sensitive documents on-premise. No data leaves the building. The benchmark scores don't change.</div>
              </div>
              <div class="usecase-card">
                <div class="usecase-accent-line"></div>
                <div class="usecase-title">The founder who can't afford to lose context</div>
                <div class="usecase-body">Decisions made in January affect architecture in April. Your agents don't know why you made those choices — so they undo them. Kores OS extracts every architectural decision as a typed object. Agents consult the decision graph before acting. They stop working against your past self.</div>
              </div>
            </div>
          </div>
        </section>

        <section class="cta-section">
          <div class="cta-inner">
            <div class="cta-eyebrow">Built for your stack</div>
            <h2 class="cta-headline">Want to know exactly<br>where Kores OS fits?</h2>
            <p class="cta-body">Describe your current setup — what tools you use, how your agents work, what keeps breaking. We'll map exactly where Kores OS plugs in and what changes on day one.</p>
            <div class="cta-buttons">
              <a href="https://cal.com/kores/discovery" class="cta-primary" target="_blank">Map my workspace &rarr;</a>
              <a href="https://github.com/JaxsonDLauw/kores-os" class="cta-secondary" target="_blank">See the source</a>
            </div>
            <div class="cta-note">No pitch. No deck. Just a direct answer.</div>
          </div>
        </section>

        <section class="positioning-section" id="positioning">
          <div class="positioning-line1">Most AI products are made of AI.</div>
          <div class="positioning-line2">Kores OS is made<br>for AI.</div>
          <div class="positioning-line3">The model is Coke. We're the fridge.<br>Ollama, Claude, Cursor, Codex — they all work better when they start with a structured, queryable workspace. That's what Kores OS builds.</div>
        </section>


## STEP 3 — ADD GSAP ANIMATIONS

Find this exact comment in the script block:
            // ========================================
            // LIVE DEMO

Insert the following JavaScript immediately BEFORE that comment:

            // Use case cards
            gsap.utils.toArray('.usecase-card').forEach((card, i) => {
              gsap.to(card, {
                scrollTrigger: { trigger: card, start: 'top 85%' },
                y: 0, opacity: 1, duration: 0.7, delay: i * 0.1, ease: 'power2.out'
              });
            });

            // Positioning statement
            gsap.to('.positioning-line1', {
              scrollTrigger: { trigger: '.positioning-section', start: 'top 75%' },
              y: 0, opacity: 1, duration: 0.6, ease: 'power2.out'
            });
            gsap.to('.positioning-line2', {
              scrollTrigger: { trigger: '.positioning-section', start: 'top 75%' },
              y: 0, opacity: 1, duration: 0.6, delay: 0.25, ease: 'power2.out'
            });
            gsap.to('.positioning-line3', {
              scrollTrigger: { trigger: '.positioning-section', start: 'top 75%' },
              y: 0, opacity: 1, duration: 0.6, delay: 0.5, ease: 'power2.out'
            });


## STEP 4 — VERIFY IN BROWSER

Start a local server:
cd "C:\Users\Licqu\Desktop\Claude Code + Antigravity skill workspace\kores-knowledge-os\site"
python -m http.server 8081

Open Chrome. Navigate to http://localhost:8081

Scroll to each new section and screenshot:
1. LLM section — two cards side by side, code blocks visible
2. Use cases — four cards in 2x2 grid
3. CTA — two buttons, correct text
4. Positioning — three lines animate in on scroll

Check DevTools console — must show zero errors.
Check mobile at 390px — all sections stack correctly.

Fix any issues found. Save the file.
Update kores-wiki/runtime/wip.md and log.md.
Do NOT push. Report when done.
