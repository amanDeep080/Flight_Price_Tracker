from flask import Flask, render_template, request, jsonify
import requests
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

app = Flask(__name__)

# Load environment variables for email credentials
load_dotenv()
EMAIL_ADDRESS = os.getenv('EMAIL_ADDRESS')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')

FLIGHTAPI_KEY = '6801ea2d0d87a5b05fb8a843'
RAPIDAPI_KEY = '333673a0e5mshcaff89ec4bcdab6p1d0852jsn400a67f197f3'
RAPIDAPI_HOST = 'aerodatabox.p.rapidapi.com'

def format_time(time_str):
    try:
        return datetime.strptime(time_str, "%Y-%m-%dT%H:%M:%S").strftime("%d %b %Y %I:%M %p")
    except:
        return time_str

def calculate_duration(start, end):
    try:
        fmt = "%Y-%m-%dT%H:%M:%S"
        dep_time = datetime.strptime(start, fmt)
        arr_time = datetime.strptime(end, fmt)
        return int((arr_time - dep_time).total_seconds() / 60)
    except:
        return "N/A"

def get_airline_names_from_aerodata(airport_code):
    url = f"https://aerodatabox.p.rapidapi.com/flights/airports/iata/{airport_code}"
    params = {
        "offsetMinutes": "-120",
        "durationMinutes": "720",
        "withLeg": "true",
        "direction": "Both",
        "withCancelled": "true",
        "withCodeshared": "true",
        "withCargo": "true",
        "withPrivate": "true",
        "withLocation": "false"
    }
    headers = {
        "x-rapidapi-host": RAPIDAPI_HOST,
        "x-rapidapi-key": RAPIDAPI_KEY
    }
    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        departures = data.get('departures', [])
        return [f.get('airline', {}).get('name', 'Unknown') for f in departures][:5]
    except Exception as e:
        print(f"Aerodatabox error: {e}")
        return ['Unknown'] * 5

def send_email(to_email, subject, body):
    msg = MIMEMultipart()
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = to_email
    msg['Subject'] = subject

    msg.attach(MIMEText(body, 'html'))

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
        print(f"✅ Email sent to {to_email}")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/get_flights', methods=['POST'])
def get_flights():
    origin = request.form.get('origin').strip().upper()
    destination = request.form.get('destination').strip().upper()
    date = request.form.get('date').strip()
    user_email = request.form.get('email').strip()

    url = f"https://api.flightapi.io/onewaytrip/{FLIGHTAPI_KEY}/{origin}/{destination}/{date}/1/0/0/Economy/USD"
    response = requests.get(url)

    if response.status_code != 200:
        return render_template("index.html", error="❌ Failed to fetch data from FlightAPI.io")

    data = response.json()
    itineraries = data.get('itineraries', [])
    legs_data = {leg['id']: leg for leg in data.get('legs', [])}
    carriers = {c['id']: c['name'] for c in data.get('carriers', [])}
    places = {p['id']: p['name'] for p in data.get('places', [])}

    aerodata_airlines = get_airline_names_from_aerodata(origin)

    flights_info = []
    email_body = f"<h2>Flight search results from {origin} to {destination} on {date}</h2><ul>"

    for i, itinerary in enumerate(itineraries[:5]):
        try:
            leg_id = itinerary['leg_ids'][0]
            leg = legs_data.get(leg_id)
            departure_time = format_time(leg.get('departure'))
            arrival_time = format_time(leg.get('arrival'))
            duration = calculate_duration(leg.get('departure'), leg.get('arrival'))
            departure_airport = places.get(leg.get('origin_place_id'), 'Unknown')
            arrival_airport = places.get(leg.get('destination_place_id'), 'Unknown')
            airline_name = (
                aerodata_airlines[i] if i < len(aerodata_airlines)
                else carriers.get(leg.get('carriers', [])[0], 'Unknown')
            )
            price = round(itinerary['pricing_options'][0]['price']['amount'] * 86, 2)
            currency = itinerary['pricing_options'][0]['price'].get('currency', 'INR')

            flights_info.append({
                'airline': airline_name,
                'from': f"{departure_airport} at {departure_time}",
                'to': f"{arrival_airport} at {arrival_time}",
                'duration': f"{duration} mins",
                'price': f"{price} {currency}"
            })

            email_body += f"<li><strong>{airline_name}</strong><br>From: {departure_airport} at {departure_time}<br>To: {arrival_airport} at {arrival_time}<br>Duration: {duration} mins<br>Price: {price} {currency}</li><br>"

        except Exception as e:
            print(f"Error parsing flight {i + 1}: {e}")

    email_body += "</ul><p>Thank you for using our Flight Price Tracker!</p>"

    if user_email:
        send_email(user_email, "Your Flight Price Tracker Results", email_body)

    return render_template("index.html", flights=flights_info, origin=origin, destination=destination, date=date)

if __name__ == '__main__':
    app.run(debug=True)
