"""Vägledningen för bedömningen (migration 0015): punkter som admin skriver
under Inställningar och som visas under en röd flik på bedömningssidan och
medlemmarnas svarssida. Tomt fält = ingen flik."""

from app import instans
from tests.conftest import (
    csrf_fran,
    ge_token,
    klient_fabrik,  # noqa: F401  (fixture)
    logga_in,
    seed_trad,
    skapa_medlem,
)

LISTA = """Det här är behov på en hög nivå
- Svara utifrån er verksamhet

• Glöm inte lärosätets perspektiv
"""


def test_punkterna_skalas_fran_tomma_rader_och_punkttecken():
    assert instans.Instans(vagledning=LISTA).vagledning_punkter == [
        "Det här är behov på en hög nivå",
        "Svara utifrån er verksamhet",
        "Glöm inte lärosätets perspektiv",
    ]
    assert instans.Instans().vagledning_punkter == []


def test_ingen_flik_utan_vagledning(client, app_db, klient_fabrik):
    seed_trad(app_db)
    medlem = skapa_medlem(app_db, "Uppsala universitet")
    logga_in(client, app_db)
    assert "data-vagledning" not in client.get("/bedomning").text
    klient = klient_fabrik()
    klient.get(f"/svara/{ge_token(app_db, medlem)}", follow_redirects=False)
    svarssida = klient.get("/svara").text
    assert "data-vagledning" not in svarssida
    assert "den röda fliken" not in svarssida


def test_vagledningen_sparas_och_syns_for_forvaltare_och_medlem(client, app_db, klient_fabrik):
    seed_trad(app_db)
    medlem = skapa_medlem(app_db, "Uppsala universitet")
    logga_in(client, app_db)
    sida = client.get("/installningar").text
    assert 'name="vagledning"' in sida

    svar = client.post("/installningar", data={
        "vagledning": LISTA, "csrf_token": csrf_fran(sida)}, follow_redirects=False)
    assert svar.status_code == 303
    assert instans.las(app_db).vagledning == LISTA.strip()

    bedomning = client.get("/bedomning").text
    assert "data-vagledning" in bedomning
    assert "<li>Svara utifrån er verksamhet</li>" in bedomning
    assert "<li>Glöm inte lärosätets perspektiv</li>" in bedomning

    klient = klient_fabrik()
    klient.get(f"/svara/{ge_token(app_db, medlem)}", follow_redirects=False)
    svarssida = klient.get("/svara").text
    assert "data-vagledning" in svarssida
    assert "<li>Det här är behov på en hög nivå</li>" in svarssida
    # Introtexten pekar på fliken, men bara när det finns råd att läsa.
    assert "(den röda fliken till höger)" in svarssida
    # Bara på bedömningen, inte på varje sida.
    assert "data-vagledning" not in client.get("/trad").text


def test_vagledningen_escapas(client, app_db):
    seed_trad(app_db)
    skapa_medlem(app_db, "Uppsala universitet")
    instans.spara(app_db, vagledning="<script>x</script>")
    logga_in(client, app_db)
    sida = client.get("/bedomning").text
    assert "<script>x</script>" not in sida
    assert "<li>&lt;script&gt;x&lt;/script&gt;</li>" in sida


def test_vagledningen_fylls_i_formularet(client, app_db):
    """Formuläret skickar alla fält, så den sparade texten måste stå i
    textrutan — annars tömmer nästa sparning av något annat vägledningen."""
    instans.spara(app_db, vagledning="Punkt")
    logga_in(client, app_db)
    sida = client.get("/installningar").text
    assert ">Punkt</textarea>" in sida
