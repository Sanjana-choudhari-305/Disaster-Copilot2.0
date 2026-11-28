-- ==========================================
-- INITIAL DATA: DATA SOURCES
-- ==========================================

INSERT INTO data_sources
    (source_name, source_type, base_url)
VALUES
    (
        'Open-Meteo',
        'WEATHER',
        'https://api.open-meteo.com'
    ),
    (
        'USGS',
        'SEISMIC',
        'https://earthquake.usgs.gov/fdsnws/event/1'
    ),
    (
        'GDACS',
        'DISASTER',
        'https://www.gdacs.org/gdacsapi/'
    ),
    (
        'OpenStreetMap',
        'MAP',
        'https://overpass-api.de/api/interpreter'
    )
ON CONFLICT (source_name) DO NOTHING;