-- Operational data never enters the synthetic demo projections.
CREATE TABLE accounts (
 login text PRIMARY KEY, password_hash text NOT NULL, enabled boolean NOT NULL DEFAULT true
);
CREATE TABLE sessions (
 digest text PRIMARY KEY, login text NOT NULL REFERENCES accounts, csrf_digest text NOT NULL,
 created timestamptz NOT NULL DEFAULT now(), expires timestamptz NOT NULL, revoked timestamptz
);
CREATE INDEX sessions_account ON sessions(login,expires);
CREATE TABLE login_limits (bucket text PRIMARY KEY, since timestamptz NOT NULL, hits int NOT NULL);
CREATE TABLE memberships (
 contest text REFERENCES contests, login text REFERENCES accounts,
 authority text NOT NULL CHECK(authority IN ('participant','setter','reviewer','director')),
 participant text, enabled boolean NOT NULL DEFAULT true,
 PRIMARY KEY(contest,login), UNIQUE(contest,participant),
 CHECK ((authority='participant')=(participant IS NOT NULL)),
 FOREIGN KEY(contest,participant) REFERENCES participants
);
CREATE TABLE assignments (
 contest text, login text, problem text, PRIMARY KEY(contest,login,problem),
 FOREIGN KEY(contest,login) REFERENCES memberships, FOREIGN KEY(contest,problem) REFERENCES problems
);
CREATE TABLE receipts (
 contest text, id text, owner text NOT NULL, problem text NOT NULL, attempt text,
 subject text NOT NULL CHECK(length(subject) BETWEEN 3 AND 120),
 description text NOT NULL CHECK(length(description) BETWEEN 8 AND 3000),
 created timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(contest,id), UNIQUE(contest,id,problem),
 FOREIGN KEY(contest,owner) REFERENCES memberships, FOREIGN KEY(contest,problem) REFERENCES problems,
 FOREIGN KEY(contest,attempt) REFERENCES attempts
);
CREATE INDEX receipt_owner ON receipts(contest,owner,created);
CREATE TABLE cases (
 contest text, id text, problem text NOT NULL, title text NOT NULL,
 severity text NOT NULL CHECK(severity IN ('High','Medium','Low')),
 state text NOT NULL DEFAULT 'Open' CHECK(state IN ('Open','Investigating','Awaiting evidence','Ready for review','Resolved','Dismissed','Reopened')),
 version int NOT NULL DEFAULT 1 CHECK(version>0), setter text, source text,
 created timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(contest,id), UNIQUE(contest,id,problem),
 FOREIGN KEY(contest,problem) REFERENCES problems,
 FOREIGN KEY(contest,setter) REFERENCES memberships,
 FOREIGN KEY(contest,source,problem) REFERENCES incidents(contest,incident,problem)
);
CREATE TABLE groupings (
 contest text, case_id text, receipt text, problem text NOT NULL,
 PRIMARY KEY(contest,case_id,receipt),
 FOREIGN KEY(contest,case_id,problem) REFERENCES cases(contest,id,problem),
 FOREIGN KEY(contest,receipt,problem) REFERENCES receipts(contest,id,problem)
);
CREATE TABLE evidence_versions (
 contest text, id text, case_id text NOT NULL, version int NOT NULL, problem text NOT NULL,
 source text NOT NULL, statement int NOT NULL, snapshot text NOT NULL,
 report jsonb NOT NULL, PRIMARY KEY(contest,id),
 UNIQUE(contest,id,case_id,problem),
 FOREIGN KEY(contest,case_id,problem) REFERENCES cases(contest,id,problem),
 FOREIGN KEY(contest,problem,statement) REFERENCES statements,
 FOREIGN KEY(contest,source,problem) REFERENCES incidents(contest,incident,problem),
 FOREIGN KEY(contest,snapshot) REFERENCES snapshots
);
CREATE TABLE corrections (
 contest text, id text, case_id text NOT NULL, problem text NOT NULL, author text NOT NULL,
 evidence text NOT NULL, rationale text NOT NULL CHECK(length(rationale)>=8),
 candidates jsonb NOT NULL CHECK(jsonb_typeof(candidates)='array'),
 created timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(contest,id), UNIQUE(contest,id,problem),
 FOREIGN KEY(contest,author) REFERENCES memberships,
 FOREIGN KEY(contest,evidence,case_id,problem) REFERENCES evidence_versions(contest,id,case_id,problem)
);
CREATE TABLE reviews (
 contest text, id text, proposal text NOT NULL, problem text NOT NULL,
 state text NOT NULL DEFAULT 'Queued' CHECK(state IN ('Queued','Scored','Calculated','Pending','Approved','Rejected','More evidence')),
 result jsonb, report jsonb, PRIMARY KEY(contest,id), UNIQUE(contest,proposal), UNIQUE(contest,id,problem),
 FOREIGN KEY(contest,proposal,problem) REFERENCES corrections(contest,id,problem)
);
CREATE TABLE active_reviews (
 contest text, problem text, review text NOT NULL, PRIMARY KEY(contest,problem),
 FOREIGN KEY(contest,review,problem) REFERENCES reviews(contest,id,problem)
);
CREATE TABLE decisions (
 contest text, review text, director text NOT NULL, outcome text NOT NULL CHECK(outcome IN ('Approved','Rejected')),
 previous text, rationale text NOT NULL CHECK(length(rationale)>=8), created timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(contest,review), FOREIGN KEY(contest,review) REFERENCES reviews,
 FOREIGN KEY(contest,previous) REFERENCES reviews, FOREIGN KEY(contest,director) REFERENCES memberships
);
CREATE TABLE requests (
 contest text, actor text, operation text, key text, fingerprint text NOT NULL, receipt jsonb NOT NULL,
 created timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(contest,actor,operation,key),
 FOREIGN KEY(contest,actor) REFERENCES memberships
);
CREATE TABLE audit (
 seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 contest text NOT NULL, actor text NOT NULL, action text NOT NULL, resource text NOT NULL,
 case_id text, before_state jsonb, after_state jsonb NOT NULL, correlation text NOT NULL,
 snapshot text, rationale text, created timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(contest,actor) REFERENCES memberships, FOREIGN KEY(contest,case_id) REFERENCES cases,
 FOREIGN KEY(contest,snapshot) REFERENCES snapshots
);
CREATE INDEX audit_case ON audit(contest,case_id,seq);
CREATE TABLE workers (id text PRIMARY KEY, heartbeat timestamptz NOT NULL);
CREATE TABLE jobs (
 contest text, id text, kind text NOT NULL CHECK(kind IN ('complaint','import','investigation','simulation','impact','notification')),
 actor text NOT NULL, resource text NOT NULL, case_id text, version int, snapshot text,
 state text NOT NULL DEFAULT 'Ready' CHECK(state IN ('Ready','Leased','Retry waiting','Completed','Failed','Quarantined','Superseded')),
 priority int NOT NULL DEFAULT 0 CHECK(priority BETWEEN 0 AND 10),
 created timestamptz NOT NULL DEFAULT now(), scheduled timestamptz NOT NULL DEFAULT now(),
 attempts int NOT NULL DEFAULT 0, budget int NOT NULL CHECK(budget>0),
 token text, lease timestamptz, heartbeat timestamptz, finished timestamptz, failure text, output jsonb,
 PRIMARY KEY(contest,id), FOREIGN KEY(contest,actor) REFERENCES memberships,
 FOREIGN KEY(contest,case_id) REFERENCES cases, FOREIGN KEY(contest,snapshot) REFERENCES snapshots,
 CHECK((state='Leased')=(token IS NOT NULL AND lease IS NOT NULL)), CHECK(attempts BETWEEN 0 AND budget)
);
CREATE INDEX due_jobs ON jobs(state,scheduled,created);
CREATE INDEX expired_jobs ON jobs(lease) WHERE state='Leased';
CREATE TABLE job_attempts (
 contest text, job text, attempt int, worker text NOT NULL, started timestamptz NOT NULL DEFAULT clock_timestamp(),
 ended timestamptz, outcome text, PRIMARY KEY(contest,job,attempt), FOREIGN KEY(contest,job) REFERENCES jobs
);
CREATE TABLE outbox (
 contest text, event text, recipient text NOT NULL, message text NOT NULL, job text NOT NULL,
 created timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(contest,event),
 FOREIGN KEY(contest,recipient) REFERENCES memberships, FOREIGN KEY(contest,job) REFERENCES jobs
);
CREATE TABLE inbox (
 contest text, event text, delivered timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(contest,event), FOREIGN KEY(contest,event) REFERENCES outbox
);
CREATE TABLE bulletins (
 contest text, id text, message text NOT NULL, created timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(contest,id), FOREIGN KEY(contest) REFERENCES contests
);
DO $$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['receipts','evidence_versions','corrections','decisions','audit','outbox','inbox','requests','bulletins']
 LOOP
   EXECUTE format('CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION immutable_evidence()',t);
 END LOOP;
END $$;
