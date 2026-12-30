# quick look: does the medical model separate clinical synonyms better than MiniLM?
# downloads both models on first run
from api import config
from api.services.retrieval import STEmbedder

pairs = [
    ("heart attack", "myocardial infarction", "bone fracture"),
    ("high blood pressure", "hypertension", "low blood sugar"),
    ("kidney failure", "end stage renal disease", "liver biopsy"),
]

for name in config.EMBED_MODELS:
    m = STEmbedder(name)
    for q, pos, neg in pairs:
        v = m.encode([q, pos, neg])
        print(name.split("/")[-1], q, "| margin", round(float(v[0] @ v[1] - v[0] @ v[2]), 3))
