-- A member FK alone cannot distinguish a submission on another problem
-- within the same contest. Keep raw duplicates for incomplete input diagnostics.
CREATE FUNCTION check_candidate_source() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(hashtext(NEW.contest));
    IF EXISTS (SELECT 1 FROM runs WHERE contest=NEW.contest AND proposal=NEW.proposal)
       OR NOT EXISTS (
         SELECT 1 FROM proposals p JOIN attempts a USING (contest,problem)
         WHERE p.contest=NEW.contest AND p.proposal=NEW.proposal AND a.attempt=NEW.attempt
       ) THEN
        RAISE EXCEPTION 'sealed or out-of-scope candidate' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER candidate_source BEFORE INSERT ON candidates
    FOR EACH ROW EXECUTE FUNCTION check_candidate_source();

-- Bind persisted JSON to its relational proposal and snapshot on new and existing rows.
ALTER TABLE runs ADD COLUMN snapshot text
    GENERATED ALWAYS AS (result->>'snapshot') STORED NOT NULL,
    ADD CONSTRAINT run_snapshot FOREIGN KEY (contest,proposal,snapshot)
        REFERENCES proposals(contest,proposal,snapshot),
    ADD CONSTRAINT run_identity CHECK ((result->>'proposal') IS NOT DISTINCT FROM proposal);
