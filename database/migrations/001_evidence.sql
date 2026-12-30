CREATE TABLE contests (
 contest text PRIMARY KEY, title text NOT NULL, starts timestamptz(6) NOT NULL,
 minutes int NOT NULL CHECK (minutes BETWEEN 1 AND 1440)
);
CREATE TABLE participants (
 contest text REFERENCES contests, participant text,
 PRIMARY KEY(contest,participant)
);
CREATE TABLE problems (
 contest text REFERENCES contests, problem text, title text NOT NULL,
 PRIMARY KEY(contest,problem)
);
CREATE TABLE statements (
 contest text, problem text, version int CHECK(version>0), rule text NOT NULL,
 ambiguous boolean NOT NULL DEFAULT false,
 PRIMARY KEY(contest,problem,version),
 FOREIGN KEY(contest,problem) REFERENCES problems
);
CREATE TABLE imports (
 contest text REFERENCES contests, epoch int CHECK(epoch>=0),
 source text NOT NULL, digest text NOT NULL, observed timestamptz(6) NOT NULL,
 imported timestamptz(6) NOT NULL DEFAULT now(),
 PRIMARY KEY(contest,epoch), UNIQUE(source,contest,epoch)
);
CREATE TABLE attempts (
 contest text, attempt text, participant text NOT NULL, problem text NOT NULL,
 elapsed_us bigint NOT NULL CHECK(elapsed_us>=0), epoch int NOT NULL,
 PRIMARY KEY(contest,attempt),
 FOREIGN KEY(contest,participant) REFERENCES participants,
 FOREIGN KEY(contest,problem) REFERENCES problems,
 FOREIGN KEY(contest,epoch) REFERENCES imports
);
CREATE INDEX attempt_problem ON attempts(contest,problem,elapsed_us,attempt);
CREATE INDEX attempt_player ON attempts(contest,participant,problem);
CREATE TABLE revisions (
 contest text, attempt text, revision int CHECK(revision>0), event text NOT NULL,
 verdict text NOT NULL CHECK(verdict IN ('AC','WA','PENDING')), epoch int NOT NULL,
 PRIMARY KEY(contest,attempt,revision), UNIQUE(contest,event),
 FOREIGN KEY(contest,attempt) REFERENCES attempts,
 FOREIGN KEY(contest,epoch) REFERENCES imports
);
CREATE TABLE snapshots (
 contest text, snapshot text, epoch int NOT NULL, policy text NOT NULL CHECK(policy='icpc-synthetic-v1'),
 PRIMARY KEY(contest,snapshot), UNIQUE(contest,epoch),
 FOREIGN KEY(contest,epoch) REFERENCES imports
);
CREATE TABLE members (
 contest text, snapshot text, attempt text, revision int NOT NULL,
 PRIMARY KEY(contest,snapshot,attempt), UNIQUE(contest,snapshot,attempt,revision),
 FOREIGN KEY(contest,snapshot) REFERENCES snapshots,
 FOREIGN KEY(contest,attempt,revision) REFERENCES revisions
);
CREATE TABLE incidents (
 contest text, incident text, problem text NOT NULL, version int NOT NULL,
 title text NOT NULL, narrative text NOT NULL, severity text NOT NULL CHECK(severity IN ('High','Medium','Low')),
 status text NOT NULL CHECK(status IN ('Investigating','Needs evidence','Clarification')),
 updated timestamptz(6) NOT NULL,
 PRIMARY KEY(contest,incident), UNIQUE(contest,incident,problem),
 FOREIGN KEY(contest,problem,version) REFERENCES statements
);
CREATE TABLE complaints (
 contest text, complaint text, participant text NOT NULL, problem text NOT NULL,
 reported timestamptz(6) NOT NULL, body text NOT NULL,
 PRIMARY KEY(contest,complaint), UNIQUE(contest,complaint,problem),
 FOREIGN KEY(contest,participant) REFERENCES participants,
 FOREIGN KEY(contest,problem) REFERENCES problems
);
CREATE TABLE links (
 contest text, incident text, complaint text, problem text NOT NULL,
 PRIMARY KEY(contest,incident,complaint),
 FOREIGN KEY(contest,incident,problem) REFERENCES incidents(contest,incident,problem),
 FOREIGN KEY(contest,complaint,problem) REFERENCES complaints(contest,complaint,problem)
);
CREATE TABLE traces (
 contest text, incident text, bits text NOT NULL CHECK(bits ~ '^[01]+$'),
 observed_bits text NOT NULL CHECK(observed_bits ~ '^[01]+$' AND length(bits)=length(observed_bits)),
 pattern text NOT NULL CHECK(pattern ~ '^[01]+$'), source text NOT NULL,
 PRIMARY KEY(contest,incident), FOREIGN KEY(contest,incident) REFERENCES incidents
);
CREATE TABLE proposals (
 contest text, proposal text, incident text NOT NULL, problem text NOT NULL,
 snapshot text NOT NULL, label text NOT NULL,
 PRIMARY KEY(contest,proposal), UNIQUE(contest,proposal,snapshot),
 FOREIGN KEY(contest,incident,problem) REFERENCES incidents(contest,incident,problem),
 FOREIGN KEY(contest,snapshot) REFERENCES snapshots
);
-- Preserve raw candidate multiplicity for diagnostics. Only validated batches produce runs.
CREATE TABLE candidates (
 contest text, proposal text, line int CHECK(line>0), snapshot text NOT NULL,
 attempt text NOT NULL, revision int NOT NULL, verdict text NOT NULL CHECK(verdict IN ('AC','WA')),
 PRIMARY KEY(contest,proposal,line),
 FOREIGN KEY(contest,proposal,snapshot) REFERENCES proposals(contest,proposal,snapshot),
 FOREIGN KEY(contest,snapshot,attempt,revision) REFERENCES members(contest,snapshot,attempt,revision)
);
CREATE TABLE runs (
 contest text, proposal text, created timestamptz(6) NOT NULL DEFAULT now(),
 engine text NOT NULL, result jsonb NOT NULL CHECK(jsonb_typeof(result)='object'),
 PRIMARY KEY(contest,proposal), FOREIGN KEY(contest,proposal) REFERENCES proposals
);

CREATE FUNCTION immutable_evidence() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 RAISE EXCEPTION 'immutable evidence in %', TG_TABLE_NAME USING ERRCODE='23514';
END $$;

DO $$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['contests','participants','problems','statements','imports','attempts',
 'revisions','snapshots','members','incidents','complaints','links','traces','proposals','candidates','runs']
 LOOP
   EXECUTE format('CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION immutable_evidence()',t);
 END LOOP;
END $$;
