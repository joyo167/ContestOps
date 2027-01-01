-- Preserve the evidence, calculation and impact selected by the human reviewer.
ALTER TABLE outbox ADD COLUMN case_id text,
 ADD FOREIGN KEY(contest,case_id) REFERENCES cases;
CREATE INDEX outbox_owner ON outbox(contest,recipient,created);
CREATE INDEX evidence_by_case ON evidence_versions(contest,case_id,version);
CREATE INDEX corrections_by_case ON corrections(contest,case_id,created);
CREATE INDEX jobs_by_case ON jobs(contest,case_id,created);

CREATE FUNCTION review_transition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='INSERT' THEN
   IF NEW.state='Queued' AND NEW.result IS NULL AND NEW.report IS NULL THEN RETURN NEW; END IF;
 ELSIF TG_OP='UPDATE' AND (NEW.contest,NEW.id,NEW.problem,NEW.proposal) =
                         (OLD.contest,OLD.id,OLD.problem,OLD.proposal) THEN
   IF OLD.state='Queued' AND NEW.state='Scored' AND NEW.report IS NULL AND
      NEW.result->>'proposal'=NEW.proposal AND EXISTS(
       SELECT 1 FROM corrections p JOIN evidence_versions e ON (e.contest,e.id)=(p.contest,p.evidence)
       WHERE p.contest=NEW.contest AND p.id=NEW.proposal AND e.snapshot=NEW.result->>'snapshot'
      ) THEN RETURN NEW; END IF;
   IF NEW.result=OLD.result THEN
     IF OLD.state='Scored' AND NEW.state='Calculated' AND jsonb_typeof(NEW.report)='object'
       THEN RETURN NEW; END IF;
     IF NEW.report=OLD.report THEN
       IF OLD.state='Calculated' AND NEW.state='Pending' THEN RETURN NEW; END IF;
       IF OLD.state='Pending' AND (NEW.state='More evidence' OR EXISTS(
           SELECT 1 FROM decisions WHERE contest=NEW.contest AND review=NEW.id AND outcome=NEW.state
       )) THEN RETURN NEW; END IF;
     END IF;
   END IF;
 END IF;
 RAISE EXCEPTION 'invalid review transition' USING ERRCODE='23514';
END $$;
CREATE TRIGGER review_flow BEFORE INSERT OR UPDATE OR DELETE ON reviews
 FOR EACH ROW EXECUTE FUNCTION review_transition();

CREATE FUNCTION check_activation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NOT EXISTS (
   SELECT 1 FROM decisions d JOIN reviews r ON (r.contest,r.id)=(d.contest,d.review)
   WHERE d.contest=NEW.contest AND d.review=NEW.review AND d.outcome='Approved'
   AND r.state='Approved' AND r.problem=NEW.problem
 ) THEN RAISE EXCEPTION 'approval required' USING ERRCODE='23514'; END IF;
 RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER approval_required AFTER INSERT OR UPDATE ON active_reviews
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_activation();
