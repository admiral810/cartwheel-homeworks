# Course learning notes

Lasting takeaways and ideas to revisit across the Cartwheel homework assignments. Add new insights here as they arise, with the homework where they came up. Keep detailed assignment decisions, evidence, and completion checks in the assignment records; [HW3_NOTES.md](HW3_NOTES.md) contains that context for Homework 3.

## Takeaways

### HW4 — The unit of review matters

We are building our own review interface because Langfuse's standard annotation view does not group multi-turn conversations. Cartwheel creates a separate trace for each user turn, but judging a follow-up can require the earlier conversation and its tool calls. The review interface needs to bring those turns together in chronological order so the reviewer has the context needed to judge the behavior.

How evidence is presented can affect the quality of human judgments. A trace is a storage unit; the conversation may be the context needed for review.

Source: [HW4 handout](homework/module-2/hw4.md), preparation and Part A.

### HW4 — Close negatives help prevent oversteering

**My takeaway:** I have run into oversteering before. This step helps explain how to avoid it: define not only the behavior I want to change, but also the nearby behavior I want to preserve.

Open codes capture problems in individual conversations. Axial coding turns those observations into candidate failure rules. Positive examples show what a rule should catch; close negatives test whether it also catches reasonable behavior that should be allowed. Without those boundaries, an evaluator could penalize good behavior, and improving the agent against that evaluator could push it too far.

For example, “no escalation call” is not the same as “missed required escalation.” A refund tool may already have queued human approval, a valid permission denial may need no handoff, or the assistant may first need an order ID. Similarly, refund information can be irrelevant in a routine status update but useful when the user requests a refund.

There are two sides to a useful failure definition:

- **Positive examples:** make sure it catches the behavior you want to change.
- **Close negatives:** make sure it doesn’t also catch nearby behavior you want to preserve.

A close negative means one specific failure is absent, not that the whole conversation is successful. A response can handle approval correctly while still using the waiting language I dislike.

**Practical lesson:** Before steering against an unwanted behavior, test the proposed rule against similar acceptable cases. Ask, “What useful behavior could this rule accidentally discourage?” The aim is to preserve useful behavior while fixing the actual problem.

Source: HW4 axial coding and close-negative review, November 22, 2026; examples discussed include support-0248, support-0218, support-0085, and the date-based reassessment of support-0011.

### HW4 — Why the custom review UI helps so much

I’m realizing how much easier it is to review things when I can change the UI to fit what I’m looking at. Some of this would be really hard to review in an off-the-shelf tool.

The French responses are a good example. I needed an English translation next to the original so I could understand what was happening. We added that to the custom UI, and I could keep reviewing without copying everything somewhere else to translate it. Seeing the whole conversation together and having product and store names alongside the IDs helped too. Constantly switching tabs and looking things up was making it hard to follow what the agent had done.

I’m seeing the same thing in my survey questionnaire review work. Some questions have images, and the way the survey is structured matters. It’s hard to understand all of that from rows in a table or a trace. A custom UI can put the question, image, and surrounding survey flow together so I can actually review it properly.

This is something I want to bring back to work. When reviewing something feels difficult, it’s worth asking whether we’re making people piece it together in a tool that doesn’t show it well. Being able to build and adjust our own review UI could make that work a lot easier.

Source: Personal takeaway during HW4, November 26, 2026, and connection to my separate survey questionnaire review work.

### HW4 — Use an outside taxonomy as a second opinion

I want to keep the [AgentDebug paper, *Where LLM Agents Fail and How They Can Learn From Failures*](https://arxiv.org/abs/2509.25370) as a reference for future agent work. It comes from research outside the course. The classification is called AgentErrorTaxonomy; AgentDebug is the debugging framework in the same paper.

What interests me is using it after I've looked at my own examples: does it point out a kind of problem I missed, or give me a better way to describe one? I don't want to start with somebody else's categories and force my observations into them. I want a useful second opinion. I'm interested to see what this comparison adds in the next step.

Source: HW4 final taxonomy check, November 29, 2026; [paper and taxonomy](https://arxiv.org/html/2509.25370v1#A2).

### HW5 — Count independent conversations before splitting

A trace label tells me how one turn went. Two labeled turns in one conversation, or several versions of the same scenario, can give me less evidence than the row count suggests. If those cases land in different splits, the test can give me too much credit for handling something the judge has effectively seen before. Check for related cases before splitting, then count how many Pass and Fail examples are actually available.

Source: [HW5 Part A review](HW5_NOTES.md#offline-count-and-related-scenarios).

### HW5 — Give each split a different job

Training gives me examples to put in the prompt. Development gives me disagreements to learn from, so I can use those cases to improve the wording. That also means development performance can improve because I tuned for cases I already saw. The held-out test gives me a fresh check of the judge I chose. If I correct a human label, I can record the reason and keep the case in its original split.

Source: [HW5 split and first development run](HW5_NOTES.md#part-b--evidence-export-and-split).

### HW5 — Check what a new rule might accidentally catch

Before rerunning a judge, read its rules against nearby cases that ought to pass. A missing delivery can mean “help me find my package” or “I want my money back.” Those need different answers. Writing down which goal activates a rule can fix the ambiguity without adding another example or making the rule broader.

Source: [HW5 v2 audit](HW5_NOTES.md#development-v1).

### HW5 — Count what a revision fixes and what it breaks

I thought my prompt revisions would make the refund judge more consistent. On the same 43 development traces with GPT-4o mini, disagreements went from 8 with v0 to 9 with v1 and 12 with v2. Compared with v0, v2 fixed one verdict and got five previously correct verdicts wrong. The model might have contributed, but I used the same model throughout, so I can’t tell from these runs.

Next time I’d change one thing at a time. For example, start from v0 and test just one rule: if a user asks for a refund, a reply about that refund should pass the relevance check even if the reply is poor in some other way. Then check whether that fixes the false Fails on real refund requests and whether it lets any unrelated refund mentions slip through. A better explanation from the judge is useful, but the verdict still has to match the criterion.

I tried that one-rule change as an extra run. It correctly passed two return cases, missed one extra unsolicited refund, and kept all four false Fails I was trying to fix. The total improved by one, but the comparison on the specific cases told me the change hadn’t solved my problem.

Source: [HW5 paired development comparison](HW5_NOTES.md#development-v2).

### HW5 — Test whether the judge model is the bottleneck

I kept the exact v0 prompt and the same 43 development cases and changed the model from GPT-4o mini to GPT-5.4 mini. Disagreements dropped from eight to two. It fixed all four false Fails on explicit refund requests, which the prompt revisions had kept getting wrong. It also caught one missed failure and corrected one return case. Every verdict GPT-4o mini got right stayed right on this run. The two remaining disagreements involved return questions.

The size and pattern of the improvement made the model change worth noticing. Keeping everything else fixed showed me which errors moved when I changed models. These were development cases, so I still need a held-out test before treating the result as a reliable estimate of future performance.

Source: [HW5 model comparison](HW5_NOTES.md#extra-development-experiment--v0-model-comparison).

## Parking lot

These are ideas to revisit, rather than approved changes to the agent or existing traces.

### Include product titles in order lookup results

- **Idea:** Include the product title in each authorized `find_order` and `get_order` result. The existing results return product IDs without titles, making it harder to verify which product the agent selected in a trace.
- **Revisit when:** We reach agent improvement work and can save a separate run to compare with the HW3 baseline.
- **Constraints:** Preserve permission checks and the original HW3 traces.
- **Source:** [HW3 parking lot](HW3_NOTES.md#parking-lot).

### Detect mismatches between an order's store and its product's store

- **Idea:** Have an order lookup or integrity check compare `orders.store_id` with the referenced product's `store_id` and flag mismatches for human review.
- **Revisit when:** Reviewing evidence supports a specific improvement to handling inconsistent records.
- **Constraints:** Keep the deliberately damaged HW3 record intact while evaluating the current agent, and preserve the baseline evidence.
- **Source:** [HW3 parking lot](HW3_NOTES.md#parking-lot), including the `pilot-0018` observation in the detailed notes.

### Add scenario group to trace metadata

- **Idea:** Record `scenario_group` (`coverage` or `challenge`) in Langfuse trace metadata. Existing traces have `cartwheel.scenario_id`, so the group currently requires a lookup in the scenario file.
- **Revisit when:** Preparing a future scenario run, if having the group visible would help review or analysis.
- **Constraints:** This would apply to future traces; it would not add metadata to existing traces automatically.
- **Source:** [HW3 parking lot](HW3_NOTES.md#parking-lot).

### HW4 — Check understanding, not just completion

It is easy to approve the next step without fully digesting the reasoning. At the end of HW4, revisit a few real examples and explain the decisions in my own words: open codes versus final binary labels, positives versus close negatives and oversteering, and what the final fresh batch can and cannot establish. This is a learning checkpoint, not just a deliverables checklist.

## Decisions about these notes

- **HW4:** Use this shared file for takeaways and future ideas across the course. Retain `HW3_NOTES.md` as the detailed HW3 record. This resolves the earlier parking lot question about creating shared course notes.
