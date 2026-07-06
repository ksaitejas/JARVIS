#!/bin/bash
# Weather Skill - uses wttr.in (no API key needed)
# Usage: bash skills/weather.sh "Mumbai" 3
# Args: $1 = city, $2 = forecast days (optional, default 1)

CITY="${1:-Mumbai}"
DAYS="${2:-1}"

# Replace spaces with + for URL encoding
CITY_URL=$(echo "$CITY" | sed 's/ /+/g')

# Call wttr.in - free weather service, no API key needed
RESPONSE=$(curl -s "https://wttr.in/${CITY_URL}?format=j1" 2>/dev/null)

# Check if we got a valid response
if [ -z "$RESPONSE" ] || echo "$RESPONSE" | grep -q "error"; then
    echo "{\"error\": \"Could not fetch weather for ${CITY}\"}"
    exit 1
fi

# Parse and output clean JSON
echo "$RESPONSE" | python3 -c "
import sys, json

try:
    data = json.load(sys.stdin)
    
    current = data['current_condition'][0]
    area = data['nearest_area'][0]
    
    location = area['areaName'][0]['value']
    country = area['country'][0]['value']
    
    result = {
        'location': f'{location}, {country}',
        'temperature_c': current['temp_C'],
        'temperature_f': current['temp_F'],
        'feels_like_c': current['FeelsLikeC'],
        'condition': current['weatherDesc'][0]['value'],
        'humidity': current['humidity'],
        'wind_speed_kmph': current['windspeedKmph'],
        'wind_direction': current['winddir16Point'],
        'visibility_km': current['visibility'],
        'uv_index': current['uvIndex']
    }
    
    print(json.dumps(result, indent=2))
    
except Exception as e:
    print(json.dumps({'error': str(e)}))
    sys.exit(1)
"
