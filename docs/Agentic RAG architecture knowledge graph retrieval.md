# Agentic RAG architecture: knowledge graph retrieval

Nov 29, 2026 · @sreev

## Purpose and scope

The system is a knowledge repository that an AI agent searches by walking a graph, not a pipeline that always ends at a HIRA document. Depending on the question, the answer can be a single term definition, a list of document names, or a full hazard dossier.

- **Content today:** 36 HIRA documents of the RINL - VSP Instrumentation Department. Each is processed into a `hira.yaml` (hazards, controls, ratings, legal items, conclusion) and a `key_terms.yaml` (shared concepts).
- **Content later:** SOPs, manuals and other knowledge that joins the same graph through shared term keys.
- **Strict compliance:** answers come only from stored content. Hazard text, ratings and limits are reported as written, and `source_ref` points back to the parsed original for citation.
- **Ingestion is unchanged:** the YAML files already define every node and relationship, so HIRA content needs no entity extraction.
- **Out of scope here:** document scoring formulas, the fallback for empty retrieval, clarifying questions, answer-quality work, and Part B (organisation-specific facts supplied by employees). These belong to later modules.

## Design principles

One agent decides each step from what it has just retrieved. It replaces the two fixed paths (low-level and high-level) that both ended at the HIRA document.

1. **One index, no pre-decision.** Every searchable node (term, hazard, control, document) sits in a single index, so the agent never has to guess which store holds the answer.
2. **Traversal is a choice.** A question about "impulse line" stops at the term. A question about carbon monoxide across documents returns document names with short descriptions. Reaching the HIRA is one possible outcome, never the default.
3. **A dynamic loop, not a plan.** The agent searches, reads the results, decides the next step and repeats, like tool chaining in a ReAct agent. It does not fix a plan up front, which avoids precautionary calls that fill the context.
4. **Language by the LLM, decisions by a decision model.** Every score, ranking and yes/no is a typed call to a decision model that returns probabilities. The LLM understands, phrases and writes.
5. **Visited is not delivered.** The log keeps everything the agent touched, but only the parts judged useful go into the response.
6. **The response is structured.** Delivered content is compiled as YAML or JSON, using fields chosen from the stored keys, each tied to its source.

## Knowledge graph

&#91;embedded content: graph schema · 4 node types, 5 edge types\]

Documents own hazards, hazards are met by controls, and a document cites legal items. Documents (through their context), hazards and controls all mention terms. A term is one shared node across every document that uses it, and it can need other terms to be understood, which is how separate documents connect.

## Anchors, cards and fields

Every searchable node has an anchor text for embedding and a card for the agent to read. Cards are short, and fields are opened only on request, which keeps the context small.

| Node | Anchor and card text | Fields opened on demand |
| --- | --- | --- |
| Document (HIRA) | title, organisation, department, summary, activity, scope, hazard situations and harms, conclusion | all of `context`, `hazards`, `controls`, `legal`, `conclusion`, `not_stated` |
| Term | name, aliases, meaning, role in the document | `explanation`, `hazards`, `facts`, `needs`, `used_in`, `sources` |
| Hazard | situation, harm, explanation | `rating`, `controls`, `source_ref` |
| Control | text, explanation | `values`, `hazard`, `source_ref` |
| Legal item | reference, text, plain meaning | `requires`, `source_ref` |

- **Uniform card style.** Anchor texts are written in one style so scores from different node types are comparable. Numbers and facts stay out of anchor text because they add noise to the embedding.
- **Generic hazards carry context.** A hazard such as slip and fall appears in many documents, so its anchor includes a short line naming its parent document.
- **Resolutions.** The agent reads a node as a card (name plus one line), as selected fields, or in full. A document card is its title and summary.
- **Fields stay separate.** The loader stores each YAML field as its own property, so a tool call can return exactly the keys requested, for example the `rating` of hazard H1.
- **Embedding model.** BGE-M3 is the default candidate; Qwen3-Embedding and EmbeddingGemma are alternatives, to be settled by a bake-off on the test questions. Neo4j full-text search handles tags such as DPT, COG and BFG next to the vector search.

## The retrieval agent loop

&#91;embedded content: retrieval loop · 6 steps, 1 decision\]

The agent calls a tool, and the decision model scores the results and says whether every information need is covered. If not, the LLM proposes a step and the decision model gates it before the next tool call. A rejected step sends the agent back to propose another. Once the needs are covered, or a hard cap is hit, the agent delivers the useful parts and compiles the response pack.

## Roles: LLM and decision model

The LLM handles language, and a decision model handles every score and yes/no by returning probabilities from one forward pass instead of generated text. Baseten's elephant-1 (9B), mammoth-1 (27B) and joey-1 (2B) are the candidates. Per [Baseten's elephant-1 page](https://www.baseten.co/library/elephant-1/), elephant-1 has a 16k context window, an MIT licence and an October 2026 release. The benchmark claims are the vendor's own, so test the models on our traces first ([release post](https://baseten.co/blog/the-best-decision-models-in-the-world-mammoth-1-and-elephant-1)).

| Role | Does |
| --- | --- |
| LLM | Understands the question, phrases search queries, proposes next steps, lists what the answer needs, writes connecting text |
| Decision model | Scores relevance, approves or rejects hops, resolves ambiguity, picks fields, decides deliver or omit, decides done |

**Typed decision calls**

| Call | Type | Question it answers |
| --- | --- | --- |
| relevance | ordinal | How relevant is this candidate to the query? |
| hop worth | yes/no | Is following this edge to this node worth it, given what we already hold? |
| ambiguity | choice | Which of these matching nodes does the user mean? |
| field select | yes/no per field | Does this field help answer the query? |
| deliver | choice: full, card, omit | Does this visited node go into the response, and at what level? |
| done | yes/no per information need | Is each need covered by the evidence in the log? |

- **Thresholds.** High probability: act. Middle: take another hop or ask the LLM. Low: drop.
- **Compact state.** The decision model's input is structured and kept small because of its 16k context window.
- **Safety questions.** A wrong "done" can drop a control, so hazard queries use a higher threshold, and unresolved needs are reported in the response instead of hidden.
- **Fallback.** If a decision model proves weak on our traces, an LLM returning structured output can fill the same calls.

## Tools exposed to the agent

The agent has four tools, served like an MCP server over Neo4j. It never writes free-form database queries, so every call is predictable and logged.

| Tool | Input | Returns |
| --- | --- | --- |
| `search` | query text, optional node-type filter, number of results | Cards of the top matches from the single index, with scores |
| `expand` | node id, edge types (optional), direction, hops | Cards of neighbouring nodes, plus a count when fan-out is large |
| `read` | node id, field names or a resolution | The requested fields verbatim, with `source_ref` |
| `finish` | the delivered set | Triggers composition of the response pack |

- **Search mixes all node types.** The type filter is optional, and the agent uses it only when the question clearly implies one type.
- **Expand protects against hubs.** When a node has many links, it returns a count and the few most relevant neighbours, so a node such as carbon monoxide does not flood the context.
- **Edge descriptions.** A static table explains each edge type in plain words, so the agent knows what following it means.
- **Edge types:** a term needs another term; a document, hazard or control mentions a term; a document has hazards; a hazard is controlled by a control; a document cites a legal item.

## Retrieval log and agent state

The log records every step, while the prompt carries only a compact summary of it. That keeps both the LLM and the 16k-token decision model inside their context limits.

**Each entry holds:** the step number, the tool call and its arguments, the nodes returned with their scores, each decision-model call with its probability and the action taken, and the fields opened.

**The log is used for:**

- provenance: every delivered field traces to a node and a `source_ref`, which the citation step maps back to the parsed original;
- a visited set, so no node is fetched twice;
- session memory, so a follow-up such as "show the rest" starts from the previous nodes;
- training data for the decision model once enough traces exist;
- debugging and evaluation.

**Caps.** Hard limits on steps, hops, tokens and elapsed time end the loop even if the decision model has not said done. Voice use makes latency a real limit.

## Returned response pack

The agent returns a compiled YAML or JSON pack of what it judged useful, not everything it visited. A thin answer step then turns the pack into spoken language and translation.

| Part | Content |
| --- | --- |
| `query` | The question and the agent's interpretation |
| `items` | One entry per delivered node: node id, type, document, resolution, selected fields copied verbatim as key and value, role (answer, prerequisite or context), relevance probability, `source_ref` |
| `omitted` | A summary of what was left out, for example "12 more documents mention carbon monoxide" |
| `unresolved` | Information needs the evidence did not cover |
| `trace` | Id of the retrieval log |

**Rules**

- Ratings, limits and values are copied from the fields by reference. The LLM does not retype them.
- Each item states its resolution, so the answer step cannot claim details it only holds as a card.
- A document's `not_stated` entries are delivered when the question touches them, so gaps stay visible.
- Hub results are returned as a capped list plus a count.

## Worked examples

The same loop produces very different traces. The old low-level and high-level behaviours appear as ordinary traces, not as separate modes.

| Question | What the agent does | What it returns |
| --- | --- | --- |
| What is an impulse line? | One search. The term matches with high relevance, so no hop. | The term's meaning and explanation, its prerequisite terms as cards if useful, and no documents |
| Which HIRAs involve carbon monoxide? | Search finds the term. `expand` follows the "mentioned by" edge to documents, and the hop gate limits the fan-out. | Document cards (title and summary), a count, and an "N more" note |
| Gas smell while replacing a transmitter on a gas line (vague) | Several searches from different phrases. Relevance ranks hazards and terms, and hops go from the best matches to their documents. | The top documents, with matching hazards, controls and ratings read as fields |
| What is the rating of hazard 1 in a named HIRA? | Search lands on the document or hazard. `read` opens only `rating` and `controls`. | The rating exactly as written, with `source_ref` |

## Risks and controls

The open loop trades fixed cost for flexibility, so each risk below has a matching control.

| Risk | Control |
| --- | --- |
| The loop grows in tokens and latency | Compact state, log kept outside the prompt, search returns cards only, hard caps on steps, hops, tokens and time |
| Hub nodes such as carbon monoxide flood results | Node degree and novelty as hop-gate inputs, capped lists with counts |
| Scores from different node types are not comparable | Uniform card text, with relevance scored by the decision model on query and card together |
| Stopping early on a safety question drops a control | Higher "done" threshold for hazard queries, unresolved needs listed in the pack |
| The decision model is new and vendor-benchmarked | Test on our own traces, with LLM structured output as the fallback |
| Safety numbers are altered during composition | Values copied from fields by reference, with the LLM writing only connecting text |
| The graph disconnects as content grows | Every new source resolves its terms to existing keys in the shared term registry |

## Evaluation plan

Build a labelled test set per question type from the roadmap's test questions. Each question lists its expected nodes and, for document questions, its expected HIRA.

- **Delivery precision.** A definition question must deliver zero HIRA nodes, and a listing question must deliver cards, not dossiers.
- **Recall.** For vague situations, the right HIRA appears in the delivered set.
- **Decision quality.** Check relevance, hop and done decisions against labelled traces, and check calibration: does a probability of 0.8 mean right about 80% of the time.
- **Cost.** Steps per question, response pack size in tokens, and latency per stage.
- **Anchor diagnostic before any query.** Compare all document anchors pairwise. Near-identical pairs need more discriminating summaries.
- **Ablations.** Embedding model, anchor template variants, and with versus without the decision-model gates.

## Deferred items and open decisions

Five things are deferred to later modules, and four decisions are still open.

**Deferred**

- Document scoring and ranking formulas.
- What the agent does when retrieval returns nothing.
- Clarifying questions.
- Answer quality and the final spoken rendering.
- Part B: employee-supplied facts, to be added later as nodes attached to documents and terms.

**Open decisions**

1. Which decision model to start with (joey-1, elephant-1 or mammoth-1), after a test on our own traces.
2. Which embedding model, after a bake-off.
3. The cap values for steps, hops, tokens and time.
4. The site languages, which decide whether queries are translated before search.
