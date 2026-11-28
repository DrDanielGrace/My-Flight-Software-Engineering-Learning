# Live Flight Tracker

#### Video Demo: https://youtu.be/PTuW3GHoPZ4

#### Description:
Live Flight Tracker is a Python tool that shows aircraft reported by OpenSky for the location you search for. It shows each flight's callsign, registration country, altitude, and speed. Missing callsigns, altitudes, and speeds are shown as `Unknown`. Results print to your terminal and are saved to CSV and text files.

## How to Use
1. Run the program: `python project.py`
2. Type in any city, state, or country when prompted e.g. `London, United Kingdom`
3. View the reported flights for that location in your terminal
4. Check your folder for two generated files:
   - `flights_London__United_Kingdom.csv` for the four selected, formatted fields
   - `flights_London__United_Kingdom.txt` for the formatted report, in UTC

The filename uses up to 40 characters from the search text, with punctuation and spaces replaced by underscores. Move or rename existing reports before rerunning the same search.

## How it Works
1. You type a location
2. `get_coordinates()` sends that location to the Nominatim OpenStreetMap API and gets back the coordinates of that area
3. `get_flights()` asks OpenSky for aircraft it reports within those coordinates
4. `parse_flights()` cleans the raw data and pulls out what matters
5. The results print to your terminal and save to both a CSV and TXT file

## Dependencies
- `requests` - makes the HTTP calls to both APIs
- `csv` - built into Python, handles CSV file creation
- `datetime` - built into Python, gets current date and time
- `sys` - built into Python, handles clean error exits

Install external dependencies with:
`python -m pip install -r requirements.txt`

## Limitations
Coverage depends entirely on OpenSky Network's ground receiver infrastructure. The network works well in Europe, North America, India, and parts of Asia. Sub-Saharan Africa including Nigeria has very limited coverage because there are very few ADS-B ground receivers in the region. As a Nigerian developer I ran into this firsthand when testing over Lagos and got zero results despite flights clearly being visible on FlightRadar24. This is a known OpenSky limitation, not a bug in the code.

## Future Improvements

### V2 Features
- Departure airport
- Destination airport
- Home country of aircraft
- Distance to destination
- Time already in flight
- Estimated time remaining to destination
- Status flags: "About to take off" / "Just landed"

See `features.txt` for the full version roadmap.

#### Made with love by [Daniel Grace](https://x.com/drdanielgrace)
#### Live Data sourced from [OpenSky Network](https://opensky-network.org) and [Nominatim](https://nominatim.openstreetmap.org)
