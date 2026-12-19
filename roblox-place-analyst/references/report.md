# From reference to playable experiment

Lead with the **first decision to test**. For example, can players recognize a flooded shortcut and switch to the ridge before the warning ends? Specify what a tester does, what to observe and what would make you change the design. Keep every suggested threshold separate from measured facts.

## One report

1. **Identity and scope.** Title, creator, public URL, place and universe IDs when available, date and coverage gaps. Summarize the main player decision, replay motive and smallest playable version.
2. **Player journey.** Trace cue → action → feedback → state change → next choice. Cover onboarding, success, failure, retry and exit. For a sandbox use a local goal. Distinguish session states from persistence. Include currency sources and sinks, gating and paid shortcuts where evidenced.
3. **Map and presentation.** Connect routes, landmarks, obstacles, HUD, camera, lighting, animation, effects and audio to the decisions they communicate. State which are unseen. Identify one likely point of confusion and a test. With a screenshot, anchor changes to visible landmarks and leave unknown dimensions open. Otherwise sketch the proposed zone connections in text.
4. **Assets by zone.** Separate attributed packs, similar assets and build-it-yourself options. Include links and prioritize only what the first playtest needs. With an inventory, reference relevant properties, distinguish instance counts from unique IDs and avoid inferring placement from a class path.
5. **Proposal for my project.** State assumptions, reuse existing systems and change the goal, space or social interaction. Give a compact object tree with responsibilities. Walk one critical action from input through server checks to outcome and client feedback. Include duplicate requests, disconnects, reset and any data that must persist. Use short original Luau pseudocode when helpful. Verify unfamiliar APIs in Creator Hub.
6. **Build order.** For each step give prerequisite, Studio action and a visible pass condition. Start with a greybox loop, then address the biggest uncertainty, then list deferred work. Test success, failure and a second cycle. Include two-client checks for multiplayer. Separate tests actually performed from proposed checks.

For comparisons use a single side-by-side matrix and a shared prototype plan. For an asset-only request compress the answer to attribution, alternatives and a concrete integration check. End with the cheapest experiment that could change the recommendation.
