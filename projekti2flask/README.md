# Lentopeli 

**Tekijät:** Atte, Jeremi, Santeri

Selaimessa pelattava lentopeli. Lennä Helsingistä ympäri Eurooppaa kartalla, kerää 400 € ja palaa kotiin ennen kuin polttoaine loppuu. Lennot tuottavat CO₂-päästöjä, ja Top 5 -listalla ovat voittajat, joilla on ollut vähiten päästöjä.

## Säännöt

- Polttoainetta on 9000 km, ja jokainen lento kuluttaa sitä.
- Uudesta kentästä saa rahaa (65–125 €), jo käydystä ei.
- **Voitat**, kun palaat Helsinkiin (EFHK) vähintään 400 €:n kanssa.
- **Häviät**, jos polttoaine loppuu tai palaat liian pienellä rahamäärällä.

## Asennus

Tarvitset Python, MariaDB, HeidiSQL ja internet-yhteyden (kartta ladataan netistä).

```
pip install flask
pip install mysql-connector-python
pip install geopy
```