
"use strict";
// karttan ja markereitten luonti
console.log("UUSI KARTTA.JS LADATTU!");
const kartta = L.map("kartta", {
    minZoom: 4,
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
                        "Sijainti: " + tulos.sijainti;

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



haeKentat();
