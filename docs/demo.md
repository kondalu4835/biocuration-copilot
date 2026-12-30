# 3 minute demo

Run `make up` and `make docker-index` beforehand, and open http://localhost:5173. On the sample data, say out loud that the records are synthetic.

**0:00** One sentence: citation-backed answers over trials and abstracts, refuses when unsure.

**0:30** Ask "Which trials study semaglutide in type 2 diabetes?" Point at the citation chips.

**1:00** Ask "tell me about NCT99000002" (use a real ID after ingesting). This is the metadata route.

**1:30** Ask "Which trials are linked to drugs used for cystic fibrosis?" This goes through the graph. Show `localhost:8000/graph/neighbors?node=drug:ivacaftor`.

**2:00** Ask "What is the best recipe for sourdough bread?" It refuses. Open `has_enough_evidence` in `api/services/generation.py`.

**2:30** Say what is weak: untuned thresholds, small graph, chunk truncation. Then next steps.
