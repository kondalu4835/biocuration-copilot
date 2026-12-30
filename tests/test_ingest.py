from scripts.ingest_pubmed import parse_efetch
from scripts.ingest_trials import parse_study

XML = b"""<?xml version="1.0"?><PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>111</PMID>
<Article><Journal><JournalIssue><PubDate><Year>2024</Year></PubDate></JournalIssue></Journal>
<ArticleTitle>Effect of <i>EGFR</i> status</ArticleTitle>
<Abstract><AbstractText Label="METHODS">We did a thing.</AbstractText></Abstract>
<DataBankList><DataBank><AccessionNumberList><AccessionNumber>NCT99000001</AccessionNumber>
</AccessionNumberList></DataBank></DataBankList></Article></MedlineCitation></PubmedArticle>
<PubmedArticle><MedlineCitation><PMID>222</PMID><Article><ArticleTitle>No abstract</ArticleTitle>
</Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"""


def test_parse_study():
    study = {"protocolSection": {
        "identificationModule": {"nctId": "NCT99000001", "briefTitle": "T"},
        "conditionsModule": {"conditions": ["Asthma"]},
        "armsInterventionsModule": {"interventions": [{"name": "Drug A"}]},
    }}
    row = parse_study(study)
    assert row["conditions"] == ["Asthma"] and row["interventions"] == ["Drug A"]
    assert parse_study({}) is None


def test_parse_efetch_keeps_inline_markup_and_skips_empty():
    rows = parse_efetch(XML)
    assert [r["pmid"] for r in rows] == ["111"]
    assert rows[0]["title"] == "Effect of EGFR status"
    assert rows[0]["abstract"].startswith("METHODS:")
    assert rows[0]["nct_ids"] == ["NCT99000001"]
