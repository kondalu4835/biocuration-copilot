# Decisions

**Qdrant, with local mode as fallback.** It was a requirement, and local mode means the pipeline runs without Docker. The compose image is pinned to the client's minor version.

**NetworkX over Neo4j for now.** One less service, and a few thousand trial links fit in memory. Neo4j is the next step if queries need more than two hops.

**Rules-based router.** An LLM router costs latency and is harder to debug. Three branches cover the question types here.

**S-PubMedBert first, MiniLM second, hashing last.** The medical model should suit clinical wording better, though I have not measured that. The hashing embedder exists so tests and smoke runs need no download.

**Refusal on dense score and term overlap, not the fused score.** Reciprocal rank fusion scores depend only on rank, so the top hit of a nonsense query scores about the same as that of a good one.

**requests with pagination, no ijson.** Each API page holds 100 studies, which is small enough to parse whole.

**Dictionary entity matching, scispaCy optional.** `en_core_sci_sm` finds spans but does not type them, so the dictionary does the typing either way. It has 45 entries.

**Synthetic sample data.** The sources could not be reached while the sample was made. Made-up records are marked `synthetic`, use NCT99 IDs and get no registry link.

**Re-ranker off by default.** It adds CPU time per query and its benefit is unmeasured.
