-- ==========================================
-- TABLE 1: DATA SOURCES
-- ==========================================

CREATE TABLE IF NOT EXISTS data_sources (

    source_id BIGSERIAL PRIMARY KEY,

    source_name VARCHAR(100) UNIQUE NOT NULL,

    source_type VARCHAR(50) NOT NULL,

    base_url TEXT,

    is_active BOOLEAN DEFAULT TRUE,

    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP

);

-- ==========================================
-- TABLE 2: LOCATIONS
-- ==========================================

CREATE TABLE IF NOT EXISTS locations (

    location_id BIGSERIAL PRIMARY KEY,

    location_key VARCHAR(255) UNIQUE NOT NULL,

    country VARCHAR(100),

    country_code CHAR(2),

    state_region VARCHAR(100),

    district VARCHAR(100),

    locality VARCHAR(150),

    latitude DOUBLE PRECISION,

    longitude DOUBLE PRECISION,

    elevation DOUBLE PRECISION,

    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT valid_latitude
        CHECK (latitude IS NULL OR latitude BETWEEN -90 AND 90),

    CONSTRAINT valid_longitude
        CHECK (longitude IS NULL OR longitude BETWEEN -180 AND 180),

    CONSTRAINT valid_coordinate_pair
        CHECK ((latitude IS NULL) = (longitude IS NULL))

);

-- ==========================================
-- TABLE 3: MONITORED LOCATIONS
-- ==========================================

CREATE TABLE IF NOT EXISTS monitored_locations (

    monitor_id BIGSERIAL PRIMARY KEY,

    location_id BIGINT NOT NULL UNIQUE,

    is_active BOOLEAN DEFAULT TRUE,

    check_interval_minutes INTEGER DEFAULT 15,

    last_checked_at TIMESTAMPTZ,

    next_check_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_monitored_location
        FOREIGN KEY (location_id)
        REFERENCES locations(location_id),

    CONSTRAINT valid_check_interval
        CHECK (check_interval_minutes > 0)

);

-- ==========================================
-- TABLE 4: DATA FETCH LOGS
-- ==========================================

CREATE TABLE IF NOT EXISTS data_fetch_logs (

    fetch_id BIGSERIAL PRIMARY KEY,

    source_id BIGINT NOT NULL,

    location_id BIGINT,

    status VARCHAR(20) NOT NULL,

    http_status_code INTEGER,

    records_received INTEGER DEFAULT 0,

    error_message TEXT,

    requested_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    completed_at TIMESTAMPTZ,

    CONSTRAINT fk_fetch_source
        FOREIGN KEY (source_id)
        REFERENCES data_sources(source_id),

    CONSTRAINT fk_fetch_location
        FOREIGN KEY (location_id)
        REFERENCES locations(location_id),

    CONSTRAINT valid_fetch_status
        CHECK (status IN ('SUCCESS', 'FAILED', 'PARTIAL')),

    CONSTRAINT valid_records_received
        CHECK (records_received >= 0)

);

-- ==========================================
-- TABLE 5: WEATHER OBSERVATIONS
-- ==========================================

CREATE TABLE IF NOT EXISTS weather_observations (

    observation_id BIGSERIAL PRIMARY KEY,

    location_id BIGINT NOT NULL,

    source_id BIGINT NOT NULL,

    fetch_id BIGINT NOT NULL,

    temperature DOUBLE PRECISION,

    rainfall DOUBLE PRECISION,

    humidity DOUBLE PRECISION,

    wind_speed DOUBLE PRECISION,

    river_discharge DOUBLE PRECISION,

    observed_at TIMESTAMPTZ NOT NULL,

    fetched_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    raw_payload JSONB,

    CONSTRAINT fk_weather_location
        FOREIGN KEY (location_id)
        REFERENCES locations(location_id),

    CONSTRAINT fk_weather_source
        FOREIGN KEY (source_id)
        REFERENCES data_sources(source_id),

    CONSTRAINT fk_weather_fetch
        FOREIGN KEY (fetch_id)
        REFERENCES data_fetch_logs(fetch_id),

    CONSTRAINT unique_weather_observation
        UNIQUE (location_id, source_id, observed_at)

);

-- ==========================================
-- TABLE 6: DISASTER EVENTS
-- ==========================================

CREATE TABLE IF NOT EXISTS disaster_events (

    event_id BIGSERIAL PRIMARY KEY,

    source_id BIGINT NOT NULL,

    location_id BIGINT,

    external_event_id VARCHAR(255),

    event_fingerprint VARCHAR(255) NOT NULL,

    event_type VARCHAR(50) NOT NULL,

    magnitude DOUBLE PRECISION,

    severity VARCHAR(50),

    description TEXT,

    latitude DOUBLE PRECISION,

    longitude DOUBLE PRECISION,

    event_time TIMESTAMPTZ,

    fetched_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    raw_payload JSONB,

    CONSTRAINT fk_event_source
        FOREIGN KEY (source_id)
        REFERENCES data_sources(source_id),

    CONSTRAINT fk_event_location
        FOREIGN KEY (location_id)
        REFERENCES locations(location_id),

    CONSTRAINT unique_source_event
        UNIQUE (source_id, event_fingerprint),

    CONSTRAINT valid_event_latitude
        CHECK (latitude IS NULL OR latitude BETWEEN -90 AND 90),

    CONSTRAINT valid_event_longitude
        CHECK (longitude IS NULL OR longitude BETWEEN -180 AND 180)

);

-- ==========================================
-- TABLE 7: RISK ASSESSMENTS
-- ==========================================

CREATE TABLE IF NOT EXISTS risk_assessments (

    assessment_id BIGSERIAL PRIMARY KEY,

    location_id BIGINT NOT NULL,

    overall_score DOUBLE PRECISION,

    overall_level VARCHAR(30),

    data_status VARCHAR(30),

    trigger_type VARCHAR(20) NOT NULL,

    model_version VARCHAR(100),

    assessment_time TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_assessment_location
        FOREIGN KEY (location_id)
        REFERENCES locations(location_id),

    CONSTRAINT valid_overall_score
        CHECK (
            overall_score IS NULL
            OR overall_score BETWEEN 0 AND 100
        ),

    CONSTRAINT valid_trigger_type
        CHECK (trigger_type IN ('USER', 'MONITOR'))

);

-- ==========================================
-- TABLE 8: HAZARD ASSESSMENTS
-- ==========================================

CREATE TABLE IF NOT EXISTS hazard_assessments (

    hazard_assessment_id BIGSERIAL PRIMARY KEY,

    assessment_id BIGINT NOT NULL,

    hazard_type VARCHAR(50) NOT NULL,

    risk_score DOUBLE PRECISION,

    risk_level VARCHAR(30),

    probability DOUBLE PRECISION,

    confidence DOUBLE PRECISION,

    expected_window TEXT,

    reasons JSONB,

    recommended_actions JSONB,

    CONSTRAINT fk_hazard_assessment
        FOREIGN KEY (assessment_id)
        REFERENCES risk_assessments(assessment_id)
        ON DELETE CASCADE,

    CONSTRAINT valid_hazard_score
        CHECK (
            risk_score IS NULL
            OR risk_score BETWEEN 0 AND 100
        ),

    CONSTRAINT unique_hazard_per_assessment
        UNIQUE (assessment_id, hazard_type)

);

-- ==========================================
-- TABLE 9: ALERTS
-- ==========================================

CREATE TABLE IF NOT EXISTS alerts (

    alert_id BIGSERIAL PRIMARY KEY,

    location_id BIGINT NOT NULL,

    hazard_assessment_id BIGINT,

    source_id BIGINT,

    source_type VARCHAR(20) NOT NULL,

    external_alert_id VARCHAR(255),

    title VARCHAR(255) NOT NULL,

    message TEXT,

    severity VARCHAR(30),

    status VARCHAR(30) DEFAULT 'ACTIVE',

    issued_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    valid_until TIMESTAMPTZ,

    CONSTRAINT fk_alert_location
        FOREIGN KEY (location_id)
        REFERENCES locations(location_id),

    CONSTRAINT fk_alert_hazard
        FOREIGN KEY (hazard_assessment_id)
        REFERENCES hazard_assessments(hazard_assessment_id),

    CONSTRAINT fk_alert_source
        FOREIGN KEY (source_id)
        REFERENCES data_sources(source_id),

    CONSTRAINT valid_alert_source_type
        CHECK (source_type IN ('MODEL', 'EXTERNAL'))

);

-- Prevent duplicate external alerts
CREATE UNIQUE INDEX IF NOT EXISTS unique_external_alert
ON alerts(source_id, external_alert_id)
WHERE source_type = 'EXTERNAL'
  AND source_id IS NOT NULL
  AND external_alert_id IS NOT NULL;

-- Prevent duplicate model alerts for the same hazard assessment
CREATE UNIQUE INDEX IF NOT EXISTS unique_model_alert
ON alerts(hazard_assessment_id)
WHERE source_type = 'MODEL'
  AND hazard_assessment_id IS NOT NULL;

-- ==========================================
-- TABLE 10: EMERGENCY RESOURCES
-- ==========================================

CREATE TABLE IF NOT EXISTS emergency_resources (

    resource_id BIGSERIAL PRIMARY KEY,

    location_id BIGINT NOT NULL,

    source_id BIGINT,

    external_resource_id VARCHAR(255),

    resource_name VARCHAR(255) NOT NULL,

    resource_type VARCHAR(100),

    latitude DOUBLE PRECISION,

    longitude DOUBLE PRECISION,

    address TEXT,

    is_simulated BOOLEAN DEFAULT FALSE,

    last_seen TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_resource_location
        FOREIGN KEY (location_id)
        REFERENCES locations(location_id),

    CONSTRAINT fk_resource_source
        FOREIGN KEY (source_id)
        REFERENCES data_sources(source_id),

    CONSTRAINT valid_resource_latitude
        CHECK (latitude IS NULL OR latitude BETWEEN -90 AND 90),

    CONSTRAINT valid_resource_longitude
        CHECK (longitude IS NULL OR longitude BETWEEN -180 AND 180)

);

-- ==========================================
-- TABLE 11: RESOURCE STATUS HISTORY
-- ==========================================

CREATE TABLE IF NOT EXISTS resource_status_history (

    status_id BIGSERIAL PRIMARY KEY,

    resource_id BIGINT NOT NULL,

    available_capacity INTEGER,

    ambulance_count INTEGER,

    operational_status VARCHAR(50),

    is_estimated BOOLEAN DEFAULT TRUE,

    recorded_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_resource_status
        FOREIGN KEY (resource_id)
        REFERENCES emergency_resources(resource_id)
        ON DELETE CASCADE,

    CONSTRAINT valid_available_capacity
        CHECK (available_capacity IS NULL OR available_capacity >= 0),

    CONSTRAINT valid_ambulance_count
        CHECK (ambulance_count IS NULL OR ambulance_count >= 0)

);