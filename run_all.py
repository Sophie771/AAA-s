import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STEPS = [
    'acquire_ontime.py',     #download flight data
    'acquire_fares.py',      #download fare data
    'acquire_reference.py',  #download airport and weather station lists
    'build_station_map.py',  #link each airport to weather station
    'acquire_weather.py',    #download hourly weather data
    'verify_raw.py',         #check every file's sha-256 fingerprint
    'assess_quality_raw.py', #data quality check (before cleaning)
    'clean_ontime.py',       #clean flights
    'clean_weather.py',      #clean weather
    'clean_fares.py',        #clean fares
    'integrate.py',          #merge the datasets
    'profile_ontime.py',    #profile the flight data
    'assess_quality_integrated.py', #data quality check after merging
    'analyze.py',            #answering the questions
    'make_figures.py',       #make the figure
]

for number, script in enumerate(STEPS, start=1):
    print(f'\n=== Step {number}/{len(STEPS)}: {script} ===', flush=True)
    result = subprocess.run([sys.executable, str(ROOT / 'scripts' / script)], cwd=ROOT)
    if result.returncode != 0: 
        sys.exit(f'Stopped: {script} failed')

print('\nWorkflow finished. Results are in results/ and reports/')