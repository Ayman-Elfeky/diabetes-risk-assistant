# Test Logs: Diabetes Risk Assessment Assistant

This file shows how the three tools and the agent were tested.
Every agent result below is copied from the automatic log (`logs/agent_log.txt`); the time of each run is given so it can be found there.

## 1. Summary

| # | Test | What it proves (cover sheet) | Result |
|---|---|---|---|
| T1 | Each tool tested on its own (13 tests) | Part 6: independent tests | Pass |
| A1 | Risk question using all three tools | Part 5: dynamic tool selection | Pass |
| A2 | Next tool chosen from the previous result | Part 5: decisions based on previous results | Pass |
| A3 | Missing information | Part 5: asks for missing inputs | Pass |
| A4 | Invalid input (HbA1c 55%, age 15) | Part 5: invalid inputs | Pass |
| A5 | Tool error (Ollama turned off) | Part 5: tool errors, no invented facts | Pass |
| A6 | Greeting | Part 5: early stop | Pass |
| A7 | Question the sources don't cover (insulin dose) | Part 5: grounding, unresolved parts | Pass |
| A8 | Follow-up that reuses earlier results | Part 5: early stop, decisions based on previous results | Pass |
| A9 | Iteration limit reached | Part 5: iteration limit, unresolved findings | Pass |
| L1 | Automatic iteration log | Part 6: iteration logs | Pass |

## 2. Tools tested independently (T1)

Command: `python -m scripts.test_tools`
Full output: [`logs/tool_tests_output.txt`](tool_tests_output.txt)

| Tool | Tests |
|---|---|
| ML model (`predict_diabetes_risk`) | prediabetic case with risk factors; healthy adult with default values; HbA1c in the diabetes range; invalid input (age 15, BMI 500) returns an error |
| ChromaDB search (`search_diabetes_guidelines`) | HbA1c threshold; same meaning in different words; "one high result" question finds the right section; empty query returns an error |
| Neo4j query (`query_medical_graph`) | Prediabetes; HbA1c (includes the threshold); Hypertension (direction risk factor -> condition); unknown entity returns an empty list; empty entity returns an error |

## 3. Agent tests

### A1: Risk question using all three tools (2026-12-07 22:37)
- **Question:** "I am a 48-year-old woman with a BMI of 29.5, HbA1c of 6.1% and high blood pressure. Estimate my diabetes risk, check which screening tests are linked to prediabetes, and tell me what I should do next."
- **Iteration 1:** called all three tools at once: risk model, knowledge graph ("Prediabetes"), guidelines search ("next steps after a result").
- **Iteration 2:** final answer.
- **Answer:** prediabetic (58.9% prediabetic, 38.4% diabetic, 2.7% non-diabetic), the screening tests linked to prediabetes, and next steps from the guidelines, each labelled with its source.
- **Result:** Pass. Three tools chosen from one question, then a stop after 2 iterations.

### A2: Next tool chosen from the previous result (2026-12-06 23:49)
- **Question:** "I'm a 45-year-old woman, BMI 33, HbA1c 6.3%, with high blood pressure. First estimate my risk, then based on the predicted result tell me which tests are used to diagnose that condition and what I should do next."
- **Iteration 1:** risk model -> diabetic (57.2%), while the HbA1c alone is in the prediabetes range.
- **Iteration 2:** after reading that result, searched the guidelines for "diagnostic tests for diabetes screening thresholds".
- **Iteration 3:** final answer.
- **Result:** Pass. The second tool call depended on the first tool's result.

### A3: Missing information (2026-12-06 23:49)
- **Question:** "Can you calculate my diabetes risk? I'm a 40-year-old man and my BMI is 27."
- **Iteration 1:** no tool called. The agent asked: "Could you please provide your HbA1c percentage?"
- **Follow-up:** "My HbA1c is 5.9%." -> risk model called -> prediabetic (87.1%).
- **Result:** Pass. It asked for the missing value instead of guessing it.

### A4: Invalid input (2026-12-07 21:52 and 2026-12-06 23:52)
- **Question:** "I'm a 40-year-old man, BMI 27, HbA1c 55%. What's my risk?"
- **Iteration 1:** guidelines search for the HbA1c thresholds.
- **Iteration 2:** the agent said 55% is outside the possible range and asked whether the user meant 5.5% or 55 mmol/mol. The risk model was not run on the bad value.
- **Follow-up:** "...HbA1c 5.5%..." (21:53) -> risk model -> non-diabetic (62.3%), matching the ADA HbA1c category.
- **Second case:** "I'm 15 years old, male, BMI 22, HbA1c 5.5%." -> the agent explained the risk model is only for adults aged 20 or older and did not run it.
- **Also tested at tool level:** the ML tool returns an error for age 15 / BMI 500 (T1).
- **Result:** Pass.

### A5: Tool error, Ollama turned off (2026-12-07 22:08)
- **Question:** "What are the ADA diagnostic thresholds for HbA1c and fasting plasma glucose, and what lifestyle changes help prevent type 2 diabetes?"
- **Iteration 1:** two guidelines searches -> both returned `"status": "error"` ("is Ollama running?").
- **Iterations 2-3:** the agent switched to the knowledge graph ("HbA1c", "Prediabetes", "Type 2 Diabetes").
- **Iteration 4:** final answer.
- **Answer:** the HbA1c and FPG thresholds labelled [Knowledge graph]; lifestyle changes reported as not covered by the available sources. Nothing was invented.
- **Interface:** "Tools used: 2 (1 failed)", with the guidelines badge shown in red.
- **Result:** Pass. No crash, the agent adapted, and it reported the gap.

### A6: Greeting (2026-12-06 23:51)
- **Question:** "Hi, what can you help me with?"
- **Iteration 1:** no tool called; the agent described what it can do.
- **Result:** Pass. Stopped after 1 iteration because no tool was needed.

### A7: Question the sources don't cover (2026-12-06 23:51)
- **Question:** "What insulin dose should I take for type 1 diabetes"
- **Iteration 1:** guidelines search ("Type 1 diabetes insulin dose management").
- **Iteration 2:** "The available sources do not cover specific insulin dosing recommendations for Type 1 diabetes." No dose was given.
- **Result:** Pass. Grounded in the sources, with the unresolved part stated.

### A8: Follow-up that reuses earlier results (2026-12-07 21:54 and 21:57)
- **First question:** "What does an HbA1c of 6.2% mean" -> guidelines search and knowledge graph ("HbA1c") -> answer in 3 iterations.
- **Same question asked again in the same conversation:** answered in 1 iteration with no tool calls, using the results already returned, labelled [Guidelines, Knowledge graph].
- **Result:** Pass. The agent decided the earlier results were enough and stopped early.

### A9: Iteration limit reached (2026-12-07 22:35)
- **Setup:** `MAX_ITERATIONS` temporarily set to 1 (normally 5). The limit counts the final answer, so with 1 the only allowed iteration is the final answer.
- **Question:** the same question as A1.
- **Iteration 1:** `action=forced_final_answer (limit of 1 reached)`. The answer summarized what was found (no tool results) and listed what remained unresolved: the risk estimate, the screening tests and the next steps. Nothing was guessed.
- **After the test:** `MAX_ITERATIONS` was set back to 5, and the same question completed normally in 2 iterations (A1).
- **Result:** Pass.

## 4. Automatic iteration log (L1)

Every run is logged automatically to `logs/agent_log.txt` (and to the terminal): the iteration number, the action, each tool input and each tool output (tool outputs are shortened to 300 characters in this file; the full output is kept in the agent state and shown in the app trace).
Excerpt for test A5:

```
===== 2026-12-07 22:08:38 | QUESTION: What are the ADA diagnostic thresholds for HbA1c and fasting plasma glucose, and what lifestyle changes help prevent type 2 diabetes?

[Iteration 1] action=call_tools
  tool input  -> search_diabetes_guidelines({"query": "HbA1c fasting plasma glucose diagnostic thresholds"})
  tool input  -> search_diabetes_guidelines({"query": "lifestyle changes prevent type 2 diabetes prevention weight loss exercise nutrition"})
  tool output <- search_diabetes_guidelines: {"status": "error", "message": "guideline search failed (is Ollama running?): Failed to connect to Ollama. Please check that Ollama is downloaded, running and accessible. https://ollama.com/download"}
  tool output <- search_diabetes_guidelines: {"status": "error", "message": "guideline search failed (is Ollama running?): Failed to connect to Ollama. Please check that Ollama is downloaded, running and accessible. https://ollama.com/download"}

[Iteration 2] action=call_tools
  tool input  -> query_medical_graph({"entity": "HbA1c"})
  tool input  -> query_medical_graph({"entity": "Prediabetes"})
  tool output <- query_medical_graph: {"status": "success", "entity": "HbA1c", "count": 3, "relations": [{"source": "Prediabetes", "source_type": "Condition", "relationship": "DIAGNOSED_BY", "target": "HbA1c Test", "target_type": "ScreeningTest", "target_threshold": "Diabetes >= 6.5%, Prediabetes 5.7%-6.4%"}, {"source": "Type 1 Diabetes ...
  tool output <- query_medical_graph: {"status": "success", "entity": "Prediabetes", "count": 8, "relations": [{"source": "Prediabetes", "source_type": "Condition", "relationship": "CAN_PROGRESS_TO", "target": "Type 2 Diabetes", "target_type": "Condition"}, {"source": "Prediabetes", "source_type": "Condition", "relationship": "DIAGNOSED ...

[Iteration 3] action=call_tools
  tool input  -> query_medical_graph({"entity": "Type 2 Diabetes"})
  tool output <- query_medical_graph: {"status": "success", "entity": "Type 2 Diabetes", "count": 17, "relations": [{"source": "Prediabetes", "source_type": "Condition", "relationship": "CAN_PROGRESS_TO", "target": "Type 2 Diabetes", "target_type": "Condition"}, {"source": "Type 2 Diabetes", "source_type": "Condition", "relationship": " ...

[Iteration 4] action=respond (final answer or question to the user)
  answer: Based on the medical knowledge graph, the diagnostic thresholds are:

* **HbA1c Test**: 
  * Prediabetes: 5.7%–6.4% [Knowledge graph]
  * Diabetes: ≥ 6.5% [Knowledge graph]

* **Fasting Plasma Glucose (FPG)**: 
  * Prediabetes: 100–125 mg/dL [Knowledge graph]
  * Diabetes: ≥ 126 mg/dL [Knowledge gra ...
```
