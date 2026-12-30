# Eval set

One JSON object per line in `questions.jsonl`:

    {"id": "q01", "question": "...", "expected_refs": [], "should_refuse": false, "notes": ""}

`expected_refs` holds document ids (`NCT01234567` or `PMID12345678`). They are empty on
purpose. Fill them after ingesting real data, by reading the records yourself. Don't copy
whatever the retriever returned, that only measures whether it agrees with itself.

Questions with no labels show as `unlabelled` and are left out of hit@1, hit@5 and MRR.
q05 to q07 need PubMed data, so on the sample alone expect refusals there.

Run with `make eval`. Output goes to `eval/last_run.json`.
