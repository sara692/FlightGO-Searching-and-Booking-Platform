# Airport data

`airports.json` holds every airport with an IATA code from the OpenFlights airports database.

- Source: https://github.com/jpatokal/openflights/blob/master/data/airports.dat
- Licence: Open Database License (ODbL) 1.0, https://openflights.org/data.html
- Shape: a list of `{ "iata_code", "name", "city", "country" }`, deduplicated by IATA code and sorted by country, city and name.

The backend seeds this list into the `airports` table on startup. To refresh it, download `airports.dat`, parse the CSV with Python and drop rows without a city, country or IATA code.
