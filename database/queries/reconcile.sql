-- Run only with a validated proposal version or NULL (original).
WITH evidence AS (
 SELECT participant, problem, a.attempt, elapsed_us, coalesce(c.verdict,r.verdict) AS state
 FROM members m JOIN attempts a USING(contest,attempt)
 JOIN revisions r USING(contest,attempt,revision)
 LEFT JOIN candidates c ON (c.contest,c.snapshot,c.attempt,c.revision) =
 (m.contest,m.snapshot,m.attempt,m.revision) AND c.proposal=%s
 WHERE m.contest=%s AND m.snapshot=%s
), solved AS (
 SELECT *, min(elapsed_us) FILTER (WHERE state='AC')
 OVER (PARTITION BY participant, problem) AS first_ac FROM evidence
), points AS (
 SELECT participant,problem,first_ac/60000000 +
 20*count(*) FILTER (WHERE state='WA' AND elapsed_us<first_ac) AS cost
 FROM solved WHERE first_ac IS NOT NULL GROUP BY participant,problem,first_ac
), totals AS (
 SELECT participant,count(*) AS solves,sum(cost)::bigint AS penalty FROM points GROUP BY participant
)
SELECT participant,row_number() OVER (ORDER BY solves DESC,penalty,participant COLLATE "C") AS rank,
 solves,penalty FROM totals ORDER BY rank;
