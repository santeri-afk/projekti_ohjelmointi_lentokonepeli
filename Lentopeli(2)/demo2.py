import math
import random
import mysql.connector
from geopy.distance import geodesic
from flask import Flask, request, render_template, url_for, redirect, jsonify
import sys
from html import escape
import json

###############################
# Laita oma user ja salasana  #
###############################
YHTEYS_TIEDOT = {
    "host": "127.0.0.1",
    "port": 3306,
    "database": "flight_game",
    "user": "root",
    "password": "123#edcvBnmko=9",
    "autocommit": True,
    "collation": "utf8mb4_general_ci",
}

KOTIKENTTA = "EFHK"

# Pelin asetukset
KENTTIEN_MAARA = 15
TAVOITE_RAHA = 450

# Polttoaine
ALKU_POLTTOAINE = 12000
MAX_POLTTOAINE = 15000
BENSAN_HINTA = 0.08

# Päästöt
CO2_KERROIN = 0.25

# Lentokenttien välinen minimietäisyys
MINIMI_ETAISYYS = 200

# Cargo-palkkiot
CARGO_MIN_PALKKIO = 70
CARGO_MAX_PALKKIO = 160
CARGO_PERUSTA = 40
CARGO_KM_KERROIN = 0.06

def avaa_yhteys():
    """Avaa yhteyden tietokantaan ja palauttaa yhteysolion."""
    return mysql.connector.connect(**YHTEYS_TIEDOT)

###################################
#      Rahanrandomisointi         #
###################################
def anna_rahaa_uudesta_kentasta(kohde, kaydyt_kentat, raha):
    if kohde not in kaydyt_kentat:
        saatu_raha = random.randint(40, 70)
        raha += saatu_raha
        kaydyt_kentat.add(kohde)

        print("Uusi lentokenttä!")
        print("Sait rahaa:", saatu_raha, "€")

    else:
        print("Olet jo käynyt tällä lentokentällä.")
        print("Et saanut rahaa.")

    return raha  

def laske_cargo_palkkio(matka):
    palkkio = CARGO_PERUSTA + matka * CARGO_KM_KERROIN

    palkkio = round(palkkio)

    return max(
        CARGO_MIN_PALKKIO,
        min(palkkio, CARGO_MAX_PALKKIO)
    )
#######################################################
#     Hakee tietokannasta kenttien tiedot identillä   #
#######################################################
def hae_kentta_tiedot(yhteys, ident):
    """Hakee yhden lentokentan ICAO-tunnuksen perusteella."""
    kursori = yhteys.cursor(dictionary=True)
    sql = """SELECT ident, name, municipality, iso_country,
                    latitude_deg, longitude_deg
             FROM airport
             WHERE ident = %s"""
    kursori.execute(sql, (ident,))
    rivi = kursori.fetchone()
    kursori.close()
    return rivi

######################################################
#      Hakee kymmenen random kentän identit          #
######################################################
def lentokentat_random_10(yhteys):
    global MINIMI_ETAISYYS
    kursori = yhteys.cursor()
    sql = """SELECT ident FROM airport
             WHERE continent = 'EU' AND type = 'large_airport'
             ORDER BY RAND() LIMIT 100"""
    kursori.execute(sql)
    tulos = kursori.fetchall()
    kursori.close()

    valitut = [KOTIKENTTA]

    for rivi in tulos:
        uusi_kentta = rivi[0]

        tarpeeksi_kaukana = True

        for vanha_kentta in valitut:
            matka = etaisyys_km(yhteys,uusi_kentta,vanha_kentta)

            if matka < MINIMI_ETAISYYS:
                tarpeeksi_kaukana = False
                break

        if tarpeeksi_kaukana:
            valitut.append(uusi_kentta)

        if len(valitut) == KENTTIEN_MAARA + 1:
            break

    if len(valitut) < KENTTIEN_MAARA + 1:
        raise ValueError(
            "Sopivia lentokenttiä ei löytynyt tarpeeksi."
        )

    return valitut[1:]

###################################################################
#      yhdistää kaksi edellisttä funktiota js koodia varten       #
###################################################################

def hae_pelin_kentat(yhteys):

    tunnukset = lentokentat_random_10(yhteys)

    tunnukset = [KOTIKENTTA] + tunnukset

    kentat = []

    for tunnus in tunnukset:
        kentta = hae_kentta_tiedot(yhteys, tunnus)

        if kentta:
            kentat.append(kentta)

    return kentat

##############################################
#        laskee a ja b kentän etäisyyden     #
##############################################
def etaisyys_km(yhteys, maa1, maa2):
    tulos1 = (hae_kentta_tiedot(yhteys, maa1)["latitude_deg"], hae_kentta_tiedot(yhteys, maa1)["longitude_deg"])

    tulos2 = (hae_kentta_tiedot(yhteys, maa2)["latitude_deg"], hae_kentta_tiedot(yhteys, maa2)["longitude_deg"])
    return (geodesic(tulos1, tulos2).km)

##############################################
#         Tulokset (Top 5, tietokanta)       #
##############################################
def tallenna_tulos(yhteys, nimi, co2, raha):
    """Tallentaa voittajan nimen ja tuloksen tauluun tulokset."""
    kursori = yhteys.cursor()
    kursori.execute(
        "INSERT INTO tulokset (nimi, co2, raha) VALUES (%s, %s, %s)",
        (nimi, co2, raha))
    kursori.close()


def hae_top5(yhteys):
    """Hakee 5 parasta tulosta: vähiten päästöjä ensin, tasatilanteessa eniten rahaa."""
    kursori = yhteys.cursor(dictionary=True)
    kursori.execute(
        "SELECT nimi, co2, raha FROM tulokset ORDER BY co2 ASC, raha DESC LIMIT 5")
    rivit = kursori.fetchall()
    kursori.close()
    return rivit


def top5_html():
    """Top 5 -lista HTML-muodossa voittosivulle."""
    teksti = "<h2>Top 5 (vähiten päästöjä)</h2><ol>"
    for rivi in hae_top5(yhteys):
        teksti += f"<li>{escape(rivi['nimi'])} – {rivi['co2']} kg CO₂, {rivi['raha']} €</li>"
    return teksti + "</ol>"

########################################
#       pelin aloitus ohjeet yms       #
########################################
def pelinaloitus():
    print("\n==============================")
    print("        LENTOPELI")
    print("==============================")
    print("\nTervetuloa")
    print(f"\nLähdet matkalle Helsinki-Vantaalta ({KOTIKENTTA}) ympäri Eurooppaa.")
    print("\nTEHTÄVÄSI:")
    print(f"  - Kerää yhteensä {TAVOITE_RAHA} € lentämällä kentältä toiselle.")
    print(f"  - Polttoainetta on {ALKU_POLTTOAINE} km verran. Jokainen lento kuluttaa sitä.")
    print(f"  - Palaa lopuksi takaisin Helsinkiin ({KOTIKENTTA}).")
    print("\nVAROITUS:")
    print("  Jos polttoaine loppuu kesken matkan, peli on hävitty.")
    print("  Suunnittele reittisi siis tarkasti!")
    print("\nHyvää lentoa!\n")

#########################
#    Peli flaskilla     #
#########################

app = Flask(__name__)
@app.route('/')
def my_form():
    return render_template('aloitus.html')


@app.route('/', methods=['POST'])
def my_form_post():

    global yhteys, nykyinen_sijainti, tunnukset
    global pelaajan_nimi, raha, kaydyt_kentat
    global polttoaine, co2, cargo_tehtava
    yhteys = avaa_yhteys()

    pelaajan_nimi = request.form['text'].upper()

    nykyinen_sijainti = KOTIKENTTA
    raha = 0
    polttoaine = ALKU_POLTTOAINE
    co2 = 0
    kaydyt_kentat = {KOTIKENTTA}

    tunnukset = lentokentat_random_10(yhteys)
    tunnukset = [KOTIKENTTA] + tunnukset
    cargo_tehtava = None

    return redirect(url_for("peli_sivu"))


@app.route("/api/kentat")
def api_kentat():

    kentat = []
    global nykyinen_sijainti, raha, pelaajan_nimi
    global polttoaine, co2, kaydyt_kentat
    nykyinen_kentta = hae_kentta_tiedot(yhteys, nykyinen_sijainti)
    for tunnus in tunnukset:
        kentta = hae_kentta_tiedot(yhteys, tunnus)

        if kentta:
            kentat.append(kentta)
    
    return jsonify({
        "kentat": kentat,
        "pelaaja": pelaajan_nimi,
        "sijainnin_nimi": nykyinen_kentta["name"]
    })


@app.route('/api/etaisyys', methods=['POST'])
def api_etaisyys():
    global nykyinen_sijainti, raha, pelaajan_nimi
    global polttoaine, co2, kaydyt_kentat

    data = request.get_json()

    kohde = data.get('kohde')

    if not kohde:
        return jsonify({"virhe": "Kohde puuttuu"}), 400

    try:
        matka = round(
            etaisyys_km(yhteys, nykyinen_sijainti, kohde)
        )

        return jsonify({
            "matka": matka
        })

    except ValueError as virhe:
        return jsonify({"virhe": str(virhe)}), 400


@app.route('/api/osta_bensaa', methods=['POST'])
def osta_bensaa():
    global raha, polttoaine

    data = request.get_json(silent=True) or {}

    try:
        maara = int(data.get('maara', 0))
    except (ValueError, TypeError):
        return jsonify({"tila": "virhe", "viesti": "Virheellinen määrä."}), 400

    if maara <= 0:
        return jsonify({"tila": "virhe", "viesti": "Määrän pitää olla positiivinen."}), 400

    if polttoaine + maara > MAX_POLTTOAINE:
        return jsonify({
            "tila": "virhe",
            "viesti": f"Säiliöön mahtuu vielä {MAX_POLTTOAINE - polttoaine} km."
        }), 400

    hinta = round(maara * BENSAN_HINTA, 2)

    if raha < hinta:
        return jsonify({
            "tila": "virhe",
            "viesti": "Sinulla ei ole tarpeeksi rahaa."
        }), 400

    raha -= hinta
    polttoaine += maara

    return jsonify({
        "tila": "onnistui",
        "raha": raha,
        "polttoaine": polttoaine,
        "hinta": hinta
    })

@app.route('/api/cargo/ota', methods=['POST'])
def ota_cargo():
    global cargo_tehtava, raha, nykyinen_sijainti

    if cargo_tehtava is not None:
        return jsonify({
            "tila": "virhe",
            "viesti": "Sinulla on jo aktiivinen cargo-tehtävä."
        }), 400

    mahdolliset_kohteet = [
        kentta for kentta in tunnukset
        if kentta != nykyinen_sijainti
    ]

    if not mahdolliset_kohteet:
        return jsonify({
            "tila": "virhe",
            "viesti": "Sopivia kohteita ei löytynyt."
        }), 400

    kohde = random.choice(mahdolliset_kohteet)

    matka = round(
        etaisyys_km(yhteys, nykyinen_sijainti, kohde)
    )

    palkkio = laske_cargo_palkkio(matka) 

    lahto_kentta = hae_kentta_tiedot(yhteys, nykyinen_sijainti)
    kohde_kentta = hae_kentta_tiedot(yhteys, kohde)
    cargo_tehtava = {
        "lahto": nykyinen_sijainti,
        "kohde": kohde,
        "lahto_nimi": lahto_kentta["name"],
        "kohde_nimi": kohde_kentta["name"],
        "palkkio": palkkio
    }

    return jsonify({
        "tila": "onnistui",
        "cargo": cargo_tehtava
    })

@app.route("/peli")
def peli_sivu():
    return render_template("peli.html")

# kartta.js file fetchaa tietoa /api/lento peli koodin pyörittämiseen
@app.route('/api/lento', methods=['POST'])
def lennä():

    global nykyinen_sijainti, raha, pelaajan_nimi
    global polttoaine, co2, kaydyt_kentat, cargo_tehtava

    data = request.get_json()
    kohde = data['kohde']

    matka = round(
        etaisyys_km(yhteys, nykyinen_sijainti, kohde)
    )

    polttoaine -= matka
    co2 += round(matka * CO2_KERROIN)

    if polttoaine < 0:
        return jsonify({"tila": "havio"})

    nykyinen_sijainti = kohde
    kentta = hae_kentta_tiedot(yhteys, nykyinen_sijainti)
    sijainnin_nimi = kentta["name"]
    cargo_toimitettu = None

    if cargo_tehtava is not None:
        if nykyinen_sijainti == cargo_tehtava["kohde"]:

            raha += cargo_tehtava["palkkio"]

            cargo_toimitettu = cargo_tehtava.copy()
            cargo_tehtava = None

    if nykyinen_sijainti == KOTIKENTTA:

        if raha < TAVOITE_RAHA:
            return jsonify({"tila": "havio"})

        tallenna_tulos(yhteys, pelaajan_nimi, co2, raha)

        return jsonify({"tila": "voitto"})

    raha = anna_rahaa_uudesta_kentasta(
        nykyinen_sijainti,
        kaydyt_kentat,
        raha
    )

    return jsonify({
        "tila": "onnistui",
        "pelaaja": pelaajan_nimi,
        "sijainti": hae_kentta_tiedot(yhteys, nykyinen_sijainti)["municipality"],
        "raha": raha,
        "polttoaine": polttoaine,
        "co2": co2,
        "cargo_tehtava": cargo_tehtava,
        "cargo_toimitettu": cargo_toimitettu
    })


@app.route('/uudelleen', methods=['GET', 'POST'])
def uudelleen():
    return redirect(url_for("my_form"))
############# yhdistää loppu css peliin
@app.route('/havio', methods=['GET', 'POST'])
def havio():
    global raha, co2
    return (
        "<!DOCTYPE html><html lang='fi'><head><meta charset='UTF-8'>"
        "<link rel='stylesheet' href='/static/loppu.css'>"
        "</head><body class='loppu'>"
        "<div class='loppu-laatikko'>"
        "<h1 class='loppu-otsikko'>Hävisit pelin</h1>"
        f"<p class='loppu-raha'>Raha: {raha}€</p>"
        f"<p class='loppu-raha'>CO₂: {co2} kg</p>"
        "<a class='uudelleen-nappi' href='/uudelleen'>Pelaa uudelleen</a>"
        "</div></body></html>"
    )


@app.route('/voitto', methods=['GET', 'POST'])
def voitto():
    global raha, co2
    return (
        "<!DOCTYPE html><html lang='fi'><head><meta charset='UTF-8'>"
        "<link rel='stylesheet' href='/static/loppu.css'>"
        "</head><body class='loppu'>"
        "<div class='loppu-laatikko'>"
        "<h1 class='loppu-otsikko'>Voitit pelin</h1>"
        f"<p class='loppu-raha'>Raha: {raha}€</p>"
        f"<p class='loppu-raha'>CO₂: {co2} kg</p>"
        + top5_html() +
        "<a class='uudelleen-nappi' href='/uudelleen'>Pelaa uudelleen</a>"
        "</div></body></html>"
    )
##########################
app.run(host="127.0.0.1", port=3000, debug=True)