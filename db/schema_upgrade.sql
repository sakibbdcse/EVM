-- Idempotent, non-destructive MySQL 8.0 / MariaDB schema upgrade script.
-- Safe to run against PythonAnywhere (`yourusername$voting_db`) or local `voting_db`:
-- Select the target database first (or pass the database name on the mysql CLI),
-- e.g.: mysql -h HOST -u USER -p 'yourusername$voting_db' < db/schema_upgrade.sql
--
-- Note: For automated verification and safe schema migration using server/.env,
-- run `python server/migrate_db.py` instead.

-- 1. Ensure `elections.description` column exists
SET @has_desc := (
    SELECT COUNT(*)
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'elections'
      AND COLUMN_NAME = 'description'
);
SET @sql_desc := IF(
    @has_desc = 0,
    'ALTER TABLE `elections` ADD COLUMN `description` TEXT NULL AFTER `title`',
    'SELECT ''elections.description already exists'' AS status'
);
PREPARE stmt_desc FROM @sql_desc;
EXECUTE stmt_desc;
DEALLOCATE PREPARE stmt_desc;

-- 2. Ensure `votes.unique_voter_election` unique constraint exists
SET @has_vote_uq := (
    SELECT COUNT(*)
    FROM INFORMATION_SCHEMA.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'votes'
      AND INDEX_NAME = 'unique_voter_election'
);
SET @sql_vote_uq := IF(
    @has_vote_uq = 0,
    'ALTER TABLE `votes` ADD UNIQUE KEY `unique_voter_election` (`voter_id`, `election_id`)',
    'SELECT ''votes.unique_voter_election already exists'' AS status'
);
PREPARE stmt_vote_uq FROM @sql_vote_uq;
EXECUTE stmt_vote_uq;
DEALLOCATE PREPARE stmt_vote_uq;

-- 3. Ensure `candidates.unique_candidate_election` unique constraint exists
SET @has_cand_uq := (
    SELECT COUNT(*)
    FROM INFORMATION_SCHEMA.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'candidates'
      AND INDEX_NAME = 'unique_candidate_election'
);
SET @sql_cand_uq := IF(
    @has_cand_uq = 0,
    'ALTER TABLE `candidates` ADD UNIQUE KEY `unique_candidate_election` (`election_id`, `user_id`)',
    'SELECT ''candidates.unique_candidate_election already exists'' AS status'
);
PREPARE stmt_cand_uq FROM @sql_cand_uq;
EXECUTE stmt_cand_uq;
DEALLOCATE PREPARE stmt_cand_uq;
