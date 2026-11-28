
ALTER TABLE data_fetch_logs
ADD COLUMN endpoint_name VARCHAR(100),
ADD COLUMN raw_response JSONB;
