import csv
import datetime
import sys
from contextlib import redirect_stdout
from math import isfinite
from pathlib import Path

import requests


def main():

    # Get the user location
    location = input("Enter your location: ")

    if not location:
        sys.exit("Location cannot be empty. Please enter a valid location")

    if location.isdigit():
        sys.exit("Location cannot be a digit.")

    if len(location) < 2:
        sys.exit("Location name too short. Pls be more specific")

    min_lat, max_lat, min_lon, max_lon = get_coordinates(location)
    flights = get_flights(min_lat, max_lat, min_lon, max_lon)
    flights_data = parse_flights(flights)

    now = datetime.datetime.now(datetime.timezone.utc)
    date = now.strftime("%d %B %Y")
    time = now.strftime("%H:%M:%S")

    # Output the results
    print_header(location, date, time, flights_data)

    print_flights(flights_data)

    print_footer()

    try:
        if any(report_path(location, extension).exists() for extension in ("csv", "txt")):
            sys.exit("A report for that location already exists. Move or rename it before saving.")
        save_to_csv(location, flights_data)
        save_to_txt(location, date, time, flights_data)
    except OSError as error:
        sys.exit(f"Could not save reports: {error}")

    print("""
Thanks for your time. Hope to see you soon.""")


def request_json(service, url, **kwargs):
    try:
        response = requests.get(url, timeout=10, **kwargs)
        response.raise_for_status()
    except requests.exceptions.Timeout:
        sys.exit(f"{service} request timed out. Try again later.")
    except requests.exceptions.HTTPError as error:
        sys.exit(f"{service} returned HTTP {error.response.status_code}. Try again later.")
    except requests.exceptions.RequestException:
        sys.exit(f"Could not reach {service}. Check your connection and try again.")
    try:
        return response.json()
    except ValueError:
        sys.exit(f"{service} returned invalid JSON. Try again later.")


# Function that gets a location name eg "Lagos" and converts it a coordinate using Nominatim api for OpenSky to understand
def get_coordinates(location):
    data = request_json(
        "Nominatim",
        "https://nominatim.openstreetmap.org/search",
        params={"q": location, "format": "json", "limit": 1},
        headers={"User-Agent": "live-flight-tracker"},
    )

    if not isinstance(data, list):
        sys.exit("Nominatim returned an invalid location response.")
    if not data:
        sys.exit("Location not found. Try being more specific, eg: Lagos, Nigeria")

    try:
        bounding_box = data[0]["boundingbox"]
        if not isinstance(bounding_box, list):
            raise ValueError
        min_lat, max_lat, min_lon, max_lon = map(float, bounding_box)
    except (KeyError, TypeError, ValueError, OverflowError):
        sys.exit("Nominatim returned an invalid location response.")
    if not all(map(isfinite, (min_lat, max_lat, min_lon, max_lon))):
        sys.exit("Nominatim returned an invalid location response.")
    return min_lat, max_lat, min_lon, max_lon


# Function that uses the get_coordinates and querys OpenSky Api to get raw flight data of planes over those coordinates
def get_flights(min_lat, max_lat, min_lon, max_lon):
    data = request_json(
        "OpenSky",
        "https://opensky-network.org/api/states/all",
        params={
            "lamin": min_lat,
            "lamax": max_lat,
            "lomin": min_lon,
            "lomax": max_lon,
        },
    )

    if not isinstance(data, dict) or "states" not in data:
        sys.exit("OpenSky returned an invalid flight response.")
    states = data["states"]
    if states is not None and (
        not isinstance(states, list)
        or any(not isinstance(state, list) or len(state) < 10 for state in states)
    ):
        sys.exit("OpenSky returned an invalid flight response.")
    if not states:
        sys.exit("No flights were reported for this area. Try again later.")
    return states


# Pull out the needed flight data from get_flights and cleans it for proper output
def parse_flights(flights):

    # Empty list to store the flight data
    cleaned_flights = []

    for flight in flights:
        # We extract specific items from raw get_flights data
        callsign = (flight[1] or "").strip() or "Unknown"
        country = flight[2]
        altitude = flight[7]
        speed = flight[9]

        flight_dict = {
            "callsign": callsign,
            "country": country,
            "altitude": format_altitude(altitude),
            "speed": format_speed(speed),
        }

        # Adds the flightDict to the cleaned list
        cleaned_flights.append(flight_dict)

    return cleaned_flights

def report_path(location, extension):
    name = "".join(character if character.isalnum() else "_" for character in location)
    name = name[:40].strip("_") or "location"
    return Path.cwd() / f"flights_{name}.{extension}"


# Saves data to csv file
def save_to_csv(location, flights_data):
    filename = report_path(location, "csv")

    with filename.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file, fieldnames=["callsign", "country", "altitude", "speed"]
        )
        writer.writeheader()
        writer.writerows(flights_data)

    print(f"CSV Flight Data saved to {filename}.")


# Saves formatted data to txt file
def save_to_txt(location, date, time, flights_data):
    filename = report_path(location, "txt")

    with filename.open("x", encoding="utf-8") as file, redirect_stdout(file):
        print_header(location, date, time, flights_data)
        print_flights(flights_data)
        print_footer()

    print(f"Formatted Flight Data saved to {filename}.")


# Function that converts altitude in meters to feets and flight level
def format_altitude(altitude_meters):
    if altitude_meters is None:
        return "Unknown"

    # Convert meters to feet
    feet = float(altitude_meters * 3.28084)

    if feet <= 18000:
        return f"{feet:.0f} ft"
    else:
        flight_level = int(feet / 100)
        return f"FL{flight_level}"


# Function that converts speed from m/s to knots (nautical / hour)
def format_speed(speed_ms):
    if speed_ms is None:
        return "Unknown"
    knots = float(speed_ms * 1.94384)
    return f"{knots:.0f} kts"


# Function to print header texts
def print_header(location, date, time, flights_data):
    print("""================================================
LIVE FLIGHT TRACKER
================================================""")
    print(f"Location: {location}")
    print(f"Date: {date}")
    print(f"Time: {time} UTC")
    print(f"Total Flights Found: {len(flights_data)}")
    print("================================================")


def print_flights(flights_data):
    # Loops thrugh each flight data and output the results
    for index, flight in enumerate(flights_data, 1):
        callsign = flight["callsign"]
        country = flight["country"]
        altitude = flight["altitude"]
        speed = flight["speed"]

        print(
            f"{index}. Callsign: {callsign} || Reg. Country: {country} || Altitude: {altitude} || Speed: {speed}"
        )


# Function that prints footer details
def print_footer():
    print("================================================")
    print("Made with love by Daniel Grace")
    print("Live Data sourced from OpenSky Network and Nominatim")
    print("================================================")


if __name__ == "__main__":
    main()
