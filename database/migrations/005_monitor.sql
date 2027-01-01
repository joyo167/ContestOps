-- A replay is a separate synthetic namespace. No truth, exercise names or judge writes.
ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check;
ALTER TABLE jobs ADD CONSTRAINT jobs_kind_check CHECK(kind IN
 ('complaint','import','investigation','simulation','impact','notification','replay'));

CREATE TABLE replay_runs (
 id text PRIMARY KEY, contest text NOT NULL REFERENCES contests, seed int NOT NULL,
 population int NOT NULL CHECK(population>0), created timestamptz NOT NULL DEFAULT clock_timestamp(),
 ready boolean NOT NULL DEFAULT false, running boolean NOT NULL DEFAULT false,
 elapsed double precision NOT NULL DEFAULT 0 CHECK(elapsed>=0),
 origin timestamptz NOT NULL DEFAULT clock_timestamp(), speed int NOT NULL DEFAULT 30 CHECK(speed IN (1,5,10,30,60)),
 horizon int NOT NULL DEFAULT 3750, step_no int, UNIQUE(contest,id)
);
CREATE INDEX replay_latest ON replay_runs(contest,created DESC);
CREATE TABLE replay_manifests (
 run text PRIMARY KEY REFERENCES replay_runs, manifest jsonb NOT NULL,
 documents jsonb NOT NULL, quality jsonb NOT NULL
);
CREATE TABLE observations (
 run text REFERENCES replay_runs, seq int, event_id text NOT NULL, problem text NOT NULL,
 submitted double precision NOT NULL, arrived double precision NOT NULL, payload jsonb NOT NULL,
 PRIMARY KEY(run,seq)
);
CREATE INDEX observation_arrival ON observations(run,arrived,seq);
CREATE INDEX observation_drill ON observations(run,problem,submitted);
CREATE INDEX observation_identity ON observations(run,event_id);
CREATE TABLE feature_windows (
 run text REFERENCES replay_runs, problem text, bucket int, revision int,
 available double precision NOT NULL, metrics jsonb NOT NULL, refs text[] NOT NULL,
 PRIMARY KEY(run,problem,bucket,revision)
);
CREATE TABLE detector_configs (version text PRIMARY KEY, settings jsonb NOT NULL);
CREATE TABLE detector_executions (
 run text PRIMARY KEY REFERENCES replay_runs, config text NOT NULL REFERENCES detector_configs,
 finished timestamptz DEFAULT clock_timestamp(), windows int NOT NULL
);
CREATE TABLE statistical_alerts (
 run text REFERENCES detector_executions, alert text, problem text NOT NULL,
 detector text NOT NULL, acknowledged boolean NOT NULL DEFAULT false, dismissal text,
 PRIMARY KEY(run,alert), UNIQUE(run,alert,problem)
);
CREATE TABLE alert_revisions (
 run text, alert text, revision int, available double precision NOT NULL,
 state text NOT NULL, evidence jsonb NOT NULL, PRIMARY KEY(run,alert,revision),
 FOREIGN KEY(run,alert) REFERENCES statistical_alerts
);
CREATE INDEX alert_clock ON alert_revisions(run,available);
CREATE TABLE alert_evidence (
 run text, alert text, revision int, refs text[] NOT NULL,
 PRIMARY KEY(run,alert,revision), FOREIGN KEY(run,alert,revision) REFERENCES alert_revisions
);
CREATE VIEW recovery_events AS SELECT run,alert,revision,available,state
 FROM alert_revisions WHERE state IN ('Recovering','Recovered','Withdrawn');
CREATE TABLE alert_links (
 contest text, run text, alert text, problem text NOT NULL, case_id text NOT NULL,
 PRIMARY KEY(run,alert), FOREIGN KEY(contest,run) REFERENCES replay_runs(contest,id),
 FOREIGN KEY(run,alert,problem) REFERENCES statistical_alerts(run,alert,problem),
 FOREIGN KEY(contest,case_id,problem) REFERENCES cases(contest,id,problem)
);
