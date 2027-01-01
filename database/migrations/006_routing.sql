-- Receipt text remains immutable. Versioning serializes worker and director outcomes.
ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check;
ALTER TABLE jobs ADD CONSTRAINT jobs_kind_check CHECK(kind IN
 ('complaint','import','investigation','simulation','impact','notification','replay','classify'));

CREATE TABLE routing_events (
 contest text, receipt text, revision int CHECK(revision>0),
 action text NOT NULL CHECK(action IN ('prediction','accept_route','assign_route','correct_route','defer_route')),
 job text, actor text, fingerprint text, prediction jsonb, category text,
 created timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(contest,receipt,revision), UNIQUE(contest,job),
 FOREIGN KEY(contest,receipt) REFERENCES receipts,
 FOREIGN KEY(contest,job) REFERENCES jobs,
 FOREIGN KEY(contest,actor) REFERENCES memberships,
 CHECK(category IN ('Statement','Verdict','Execution','Standings','Access','Other')),
 CHECK((action='prediction' AND job IS NOT NULL AND actor IS NULL AND prediction IS NOT NULL AND fingerprint IS NOT NULL AND category IS NULL)
    OR (action<>'prediction' AND job IS NULL AND actor IS NOT NULL AND prediction IS NULL AND ((action='defer_route')=(category IS NULL))))
);
CREATE INDEX routing_jobs ON jobs(contest,resource,created) WHERE kind IN ('complaint','classify');
