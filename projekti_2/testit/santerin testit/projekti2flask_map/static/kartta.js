
"use strict";
// karttan ja markereitten luonti
console.log("UUSI KARTTA.JS LADATTU!");
const kartta = L.map("kartta", {
    minZoom: 5,
    maxZoom: 6,
    zoomControl: true,
    scrollWheelZoom: true,
    maxBounds: [
        [30, -30],  // Southwest corner (bottom-left)
        [75, 65]    // Northeast corner (top-right)
    ],
    maxBoundsViscosity: 1.0
}).setView([54, 15], 4);

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors"
}).addTo(kartta);


async function haeKentat() {
    try {
        const response = await fetch("/api/kentat");

        if (!response.ok) {
            throw new Error("Lentokenttien hakeminen epäonnistui");
        }

        const data = await response.json();
        const kentat = data.kentat;
        
        document.getElementById("pelaaja").textContent = "Pelaaja: " + data.pelaaja;
        document.getElementById("sijainti").textContent = "Sijainti: " + data.sijainnin_nimi;
        kentat.forEach(kentta => {

            const marker = L.marker([
                kentta.latitude_deg,
                kentta.longitude_deg
            ]).addTo(kartta);

            marker.on("click", function() {
                naytaKentta(kentta);
            });

        });

    } catch (error) {
        console.error("Virhe:", error);
    }
}



function naytaKentta(kentta) {

    const tiedot = document.getElementById("kentta-tiedot");
    const nappi = document.getElementById("lennä-nappi");


    const sijaintiTeksti =
        document.getElementById("sijainti").textContent;

    const nykyinenSijainti = sijaintiTeksti
        .replace("Sijainti:", "")
        .trim();

    tiedot.innerHTML = `
        <h3>${kentta.name}</h3>
        <p>ICAO: ${kentta.ident}</p>
        <p>Kaupunki: ${kentta.municipality}</p>
        <p>Maa: ${kentta.iso_country}</p>
        <p id="matka">Calculating distance...</p>
    `;

    nappi.disabled = false;

    fetch("/api/etaisyys", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            kohde: kentta.ident,
        })
    })
    .then(response => response.json())
    .then(data => {
        document.getElementById("matka").textContent =
            "Distance: " + data.matka + " km";
    })
    .catch(error => {
        console.error("Distance error:", error);
        document.getElementById("matka").textContent =
            "Distance could not be calculated.";
    });

    nappi.onclick = async function() {

            nappi.disabled = true;
            nappi.textContent = "Lennetään...";

            try {

                const response = await fetch("/api/lento", {

                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        kohde: kentta.ident
                    })

                });

                if (!response.ok) {
                    throw new Error("Lentopyyntö epäonnistui");
                }

                const tulos = await response.json();

                // Jos pelaaja häviää
                if (tulos.tila === "havio") {
                    window.location.href = "/havio";
                    return;
                }

                // Jos pelaaja voittaa
                if (tulos.tila === "voitto") {
                    window.location.href = "/voitto";
                    return;
                }

                // Jos lento onnistuu päivittää tiedot
                if (tulos.tila === "onnistui") {

                    document.getElementById("sijainti").textContent =
                        "Sijainti: " + tulos.sijainnin_nimi;

                    document.getElementById("raha").textContent =
                        "Raha: " + tulos.raha + " €";

                    document.getElementById("polttoaine").textContent =
                        "Polttoaine: " + tulos.polttoaine + " km";

                    document.getElementById("co2").textContent =
                        "CO₂: " + tulos.co2 + " kg";

                    tiedot.innerHTML = `
                        <h3>Lento onnistui!</h3>
                        <p>Saavuit kentälle ${tulos.sijainti}</p>
                        <p>Sait rahaa ja polttoainetta kului.</p>
                    `;
                    paivitaCargoNakyma(tulos.cargo_tehtava);

                    if (tulos.cargo_toimitettu) {
                        alert(
                            "Cargo toimitettu! Sait " +
                            tulos.cargo_toimitettu.palkkio +
                            " € palkkion!"
                        );

                        document.getElementById("raha").textContent =
                            "Raha: " + tulos.raha + " €";
                    }
                }

            } catch (error) {

                console.error("Lentovirhe:", error);
                alert("Lentäminen epäonnistui.");

            } finally {

                nappi.disabled = false;
                nappi.textContent = "Lennä tänne";

            }

        };

};

let alertTimer;

function showAlert(message) {
    const alertBox = document.getElementById("game-alert");

    alertBox.innerHTML = message;
    alertBox.style.display = "block";

    clearTimeout(alertTimer);

    alertTimer = setTimeout(() => {
        alertBox.style.display = "none";
    }, 10000);
}

document.getElementById("game-alert").addEventListener("click", () => {
    clearTimeout(alertTimer);
    document.getElementById("game-alert").style.display = "none";
});

document.getElementById("osta-bensaa").addEventListener("click", async () => {

    const maara = Number(
        document.getElementById("bensa-maara").value
    );

    try {
        const response = await fetch("/api/osta_bensaa", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                maara: maara
            })
        });

        const tulos = await response.json();

        if (!response.ok) {
            alert(tulos.viesti);
            return;
        }

        document.getElementById("raha").textContent =
            "Raha: " + tulos.raha + " €";

        document.getElementById("polttoaine").textContent =
            "Polttoaine: " + tulos.polttoaine + " km";

        alert("Ostit " + maara + " km polttoainetta!");

    } catch (error) {
        console.error("Bensan osto epäonnistui:", error);
        alert("Polttoaineen ostaminen epäonnistui.");
    }
});

document.getElementById("ota-cargo").addEventListener("click", async () => {

    try {
        const response = await fetch("/api/cargo/ota", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            }
        });

        const tulos = await response.json();

        if (!response.ok) {
            alert(tulos.viesti);
            return;
        }

        paivitaCargoNakyma(tulos.cargo);

        alert("Cargo-tehtävä vastaanotettu!");

    } catch (error) {
        console.error("Cargo-virhe:", error);
        alert("Cargo-tehtävän vastaanottaminen epäonnistui.");
    }
});

function paivitaCargoNakyma(cargo) {

    const tiedot = document.getElementById("cargo-tiedot");

    if (!cargo) {
        tiedot.textContent =
            "Ei aktiivista cargo-tehtävää.";
        return;
    }

    tiedot.innerHTML = `
        <p><b>Lähtö:</b> ${cargo.lahto_nimi}</p>
        <p><b>Kohde:</b> ${cargo.kohde_nimi}</p>
        <p><b>Palkkio:</b> ${cargo.palkkio} €</p>
        <p>Toimita rahti oikealle lentokentälle!</p>
    `;
}

haeKentat();
showAlert(`
    <h2>✈ LENTOPELI</h2>

    <h3>Tervetuloa lentäjä!</h3>

    <p>
        Lähdet matkalle Helsinki-Vantaalta (EFHK)
        ympäri Eurooppaa.
    </p>

    <h3> Tehtäväsi</h3>

    <p>
        Kerää yhteensä <b>400 €</b> lentämällä
        kentältä toiselle.
    </p>

    <p>
        Käytössäsi on <b>9000 km</b> polttoainetta.
        Jokainen lento kuluttaa sitä.
    </p>

    <p>
        Palaa lopuksi takaisin Helsinkiin (EFHK).
    </p>

    <h3 class="warning">⚠ VAROITUS</h3>

    <p class="warning">
        Jos polttoaine loppuu kesken matkan,
        peli on hävitty!
    </p>

    <p>Suunnittele reittisi siis tarkasti.</p>

    <h3>Hyvää lentoa! ✈</h3>

    <p class="close-text">
        Sulje ilmoitus klikkaamalla sitä.
    </p>
`);



