from app.rag import expand, ngram_cosine, retrieve, retrieve_scored


def test_lexical_ordena_por_relevancia():
    scored = retrieve_scored("¿Cuál es el horario de la bodega los sábados?", strategy="lexical")
    assert scored[0][0].doc_id == "OPS-01"
    assert scored == sorted(scored, key=lambda x: x[1], reverse=True)


def test_expansion_con_sinonimos():
    assert "despacho" in expand("¿Cuándo van a despachar?")


def test_ngramas_toleran_typos():
    assert ngram_cosine("bodga", "bodega") > ngram_cosine("bodga", "reembolso")


def test_hybrid_tolera_typo():
    assert retrieve("¿Cuál es el horario de la bodga?", strategy="hybrid")[0].doc_id == "OPS-01"


def test_fuera_de_alcance_no_recupera():
    assert retrieve("¿Cuál es la capital de Francia?", strategy="lexical") == []
