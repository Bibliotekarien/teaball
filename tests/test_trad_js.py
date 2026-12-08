"""Regressionsvakt för static/js/trad.js. Testsviten har ingen DOM att köra
skriptet i, så vakten läser källan och kontrollerar de egenskaper som
minnesläckan och skrivsegheten i kravträdet hängde på (2026-09-29: en flik
på 2,5 GB efter en redigeringssession, och trögt att skriva i nodformuläret).
Strängtester är trubbiga — de finns för att ändringarna inte ska städas bort
av misstag, inte som bevis på beteendet."""

import re
from pathlib import Path

TRAD_JS = (Path(__file__).resolve().parent.parent / "static" / "js" / "trad.js").read_text()


def test_sortable_destroyas_nar_htmx_stadar_bort_listan():
    # Sortable håller ett globalt register över sina listor som bara destroy()
    # rensar. Utan destroy vid htmx:beforeCleanupElement pekar registret via
    # föräldrakedjan på hela det utbytta trädet — en trädkopia per swap.
    lyssnare = re.search(
        r'addEventListener\("htmx:beforeCleanupElement",(.*?)\n  \}\);', TRAD_JS, re.S
    )
    assert lyssnare, "trad.js saknar städlyssnare för Sortable"
    assert "_sortable.destroy()" in lyssnare.group(1)
    assert "_sortable = null" in lyssnare.group(1)


def test_kompaktminnet_satter_open_bara_vid_andring():
    # Att tilldela samma värde räknas som attributändring och tvingar, med
    # details[open] i stilmallen, en stilomräkning av grenen.
    assert "if (d.open !== oppen) d.open = oppen;" in TRAD_JS
    assert not re.search(r"d\.open = !kompakterade\.has", TRAD_JS)


def test_kompaktminnet_hoppar_over_swappar_utan_grenar():
    # htmx:load kommer även för dubblettkollens span vid varje tangentpaus i
    # skapa-formuläret; den får inte utlösa en trädgenomgång.
    assert "htmx.onLoad(aterstall)" not in TRAD_JS
    assert 'el.querySelector("details")' in TRAD_JS


def test_alla_knapparna_ligger_i_egen_grupp_som_js_visar(client, app_db):
    # Vyvalet (ett läge) och alla-knapparna (engångskommandon) är grafiskt
    # åtskilda: knapparna ligger i en egen grupp under en skiljelinje, dold
    # utan JS. trad.js visar gruppen — inte bara knapparna, då linjen följer
    # gruppen.
    from tests.conftest import logga_in

    logga_in(client, app_db)
    sida = client.get("/trad").text
    grupp = sida.split("data-trad-alla-grupp", 1)[1].split("</div>", 1)[0]
    assert 'data-trad-alla="expandera"' in grupp and 'data-trad-alla="kompaktera"' in grupp
    assert "Kompakt vy" not in grupp and "Detaljerad vy" not in grupp
    assert '[data-trad-alla-grupp]' in TRAD_JS
    assert 'grupp.classList.remove("hidden")' in TRAD_JS


def test_sidomenyn_oppnar_grenar_i_bada_vyerna():
    # Grenens <li> heter nod-<id> i kravträdet men gren-<id> i bedömningen;
    # menyklicket går därför via raden, som båda har.
    assert 'getElementById("rad-" + id)' in TRAD_JS
    assert 'getElementById("nod-" + id)' not in TRAD_JS


def test_sidomenyn_markerar_aktuell_gren_utan_layoutstorm():
    # Scrollyssnaren är passiv och samlar uppdateringarna till en per bildruta.
    assert 'addEventListener("scroll", begar, { passive: true })' in TRAD_JS
    assert "requestAnimationFrame(uppdatera)" in TRAD_JS
    assert 'setAttribute("aria-current", "location")' in TRAD_JS
    # Menyn kan komma in med en senare swap (första noden i ett tomt träd):
    # lyssnarna får inte hoppas över för att menyn saknas vid sidladdning.
    assert 'if (!document.querySelector("[data-tradmeny]")) return;' not in TRAD_JS
