
-- 1. Add extra information to overall risk assessments
ALTER TABLE risk_assessments
ADD COLUMN overall_drivers JSONB,
ADD COLUMN adaptive_weights JSONB;


-- 2. Add model information to individual hazard assessments
ALTER TABLE hazard_assessments
ADD COLUMN selected_model VARCHAR(50);


-- 3. Validate hazard probability (0 to 99)
ALTER TABLE hazard_assessments
ADD CONSTRAINT valid_hazard_probability
CHECK (
    probability IS NULL
    OR (probability >= 0 AND probability <= 99)
);


-- 4. Validate hazard confidence (30 to 92)
ALTER TABLE hazard_assessments
ADD CONSTRAINT valid_hazard_confidence
CHECK (
    confidence IS NULL
    OR (confidence >= 30 AND confidence <= 92)
);
