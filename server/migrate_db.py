"""
Idempotent MySQL 8.0 / MariaDB schema verification and non-destructive migration helper.

Safe to run on PythonAnywhere (`yourusername$voting_db`) and local MySQL:
- Uses database settings from `server/.env`.
- Never drops tables, never deletes rows, and never overwrites existing data.
- Creates missing tables/columns/unique indexes using standard MySQL 8.0 INFORMATION_SCHEMA checks.

Usage:
    python migrate_db.py
    python migrate_db.py --seed   # Also inserts initial seed data with INSERT IGNORE if missing
"""

import argparse
import os
import sys
from dotenv import load_dotenv

SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
if SERVER_DIR not in sys.path:
    sys.path.insert(0, SERVER_DIR)

load_dotenv(os.path.join(SERVER_DIR, ".env"))

import config  # noqa: E402
from db_connections import _connect_mysql  # noqa: E402

TABLE_DDL = [
    (
        "addresses",
        """
        CREATE TABLE IF NOT EXISTS `addresses` (
          `id` int NOT NULL AUTO_INCREMENT,
          `division` varchar(100) NOT NULL,
          `district` varchar(100) NOT NULL,
          `city` varchar(100) DEFAULT NULL,
          `village` varchar(100) DEFAULT NULL,
          `other_address_details` text DEFAULT NULL,
          PRIMARY KEY (`id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
    ),
    (
        "users",
        """
        CREATE TABLE IF NOT EXISTS `users` (
          `id` int NOT NULL AUTO_INCREMENT,
          `username` varchar(50) NOT NULL,
          `password` varchar(128) NOT NULL,
          `email` varchar(254) DEFAULT NULL,
          `first_name` varchar(150) DEFAULT NULL,
          `last_name` varchar(150) DEFAULT NULL,
          `phone` varchar(20) DEFAULT NULL,
          `gender` enum('Male','Female','Other') DEFAULT NULL,
          `birthdate` date DEFAULT NULL,
          `nid` varchar(20) DEFAULT NULL,
          `role` enum('voter','presiding_officer','admin','super_admin') NOT NULL DEFAULT 'voter',
          `has_voted` tinyint(1) DEFAULT 0,
          `date_joined` datetime NOT NULL,
          `address_id` int DEFAULT NULL,
          `photo` varchar(255) DEFAULT NULL,
          PRIMARY KEY (`id`),
          UNIQUE KEY `username` (`username`),
          UNIQUE KEY `email` (`email`),
          UNIQUE KEY `nid` (`nid`),
          UNIQUE KEY `phone` (`phone`),
          KEY `address_id` (`address_id`),
          CONSTRAINT `users_ibfk_1` FOREIGN KEY (`address_id`) REFERENCES `addresses` (`id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
    ),
    (
        "elections",
        """
        CREATE TABLE IF NOT EXISTS `elections` (
          `id` int NOT NULL AUTO_INCREMENT,
          `title` varchar(255) NOT NULL,
          `description` text DEFAULT NULL,
          `address_id` int NOT NULL,
          `start_date` datetime NOT NULL,
          `end_date` datetime NOT NULL,
          `is_active` tinyint(1) DEFAULT 0,
          PRIMARY KEY (`id`),
          KEY `address_id` (`address_id`),
          CONSTRAINT `elections_ibfk_1` FOREIGN KEY (`address_id`) REFERENCES `addresses` (`id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
    ),
    (
        "candidates",
        """
        CREATE TABLE IF NOT EXISTS `candidates` (
          `id` int NOT NULL AUTO_INCREMENT,
          `election_id` int NOT NULL,
          `user_id` int NOT NULL,
          `description` text DEFAULT NULL,
          `symbol` varchar(255) DEFAULT NULL,
          `party` varchar(255) DEFAULT NULL,
          `slogan` varchar(255) DEFAULT NULL,
          PRIMARY KEY (`id`),
          UNIQUE KEY `unique_candidate_election` (`election_id`,`user_id`),
          KEY `election_id` (`election_id`),
          KEY `fk_candidates_user` (`user_id`),
          CONSTRAINT `candidates_ibfk_1` FOREIGN KEY (`election_id`) REFERENCES `elections` (`id`),
          CONSTRAINT `fk_candidates_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
    ),
    (
        "votes",
        """
        CREATE TABLE IF NOT EXISTS `votes` (
          `id` int NOT NULL AUTO_INCREMENT,
          `voter_id` int NOT NULL,
          `election_id` int NOT NULL,
          `candidate_id` int NOT NULL,
          `timestamp` datetime NOT NULL,
          PRIMARY KEY (`id`),
          UNIQUE KEY `unique_voter_election` (`voter_id`,`election_id`),
          KEY `voter_id` (`voter_id`),
          KEY `election_id` (`election_id`),
          KEY `candidate_id` (`candidate_id`),
          CONSTRAINT `votes_ibfk_1` FOREIGN KEY (`voter_id`) REFERENCES `users` (`id`),
          CONSTRAINT `votes_ibfk_2` FOREIGN KEY (`election_id`) REFERENCES `elections` (`id`),
          CONSTRAINT `votes_ibfk_3` FOREIGN KEY (`candidate_id`) REFERENCES `candidates` (`id`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """,
    ),
]


def _column_exists(cursor, db_name: str, table: str, column: str) -> bool:
    cursor.execute(
        """
        SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND COLUMN_NAME = %s
        """,
        (db_name, table, column),
    )
    return cursor.fetchone()[0] > 0


def _index_exists(cursor, db_name: str, table: str, index_name: str) -> bool:
    cursor.execute(
        """
        SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND INDEX_NAME = %s
        """,
        (db_name, table, index_name),
    )
    return cursor.fetchone()[0] > 0


def _insert_seed_data(cursor) -> None:
    """Non-destructive INSERT IGNORE seed helper for initial setup only."""
    cursor.execute(
        """
        INSERT IGNORE INTO `addresses` (`id`, `division`, `district`, `city`, `village`, `other_address_details`)
        VALUES (1, 'Dhaka', 'Dhaka', 'Dhaka', 'Gulshan', 'Road 12, House 45')
        """
    )

    # Password for default demo accounts: Password123!
    seed_hash = "pbkdf2:sha256:1000000$RRgJWwiDR7e7yc6w$5a344ebe93ef013de83dffaeea997bb42caa39d3f22c298514bb30517fc4ebba"
    cursor.execute(
        """
        INSERT IGNORE INTO `users`
        (`id`, `username`, `password`, `email`, `first_name`, `last_name`, `phone`, `gender`, `birthdate`, `nid`, `role`, `has_voted`, `date_joined`, `address_id`, `photo`)
        VALUES
        (100, 'superadmin', %s, 'superadmin@evm.com', 'Super', 'Administrator', '01700000001', 'Male', '1985-01-01', 'NID1000000001', 'super_admin', 0, NOW(), 1, NULL),
        (101, 'admin', %s, 'admin@evm.com', 'System', 'Admin', '01700000002', 'Male', '1988-03-15', 'NID1000000002', 'admin', 0, NOW(), 1, NULL),
        (102, 'officer', %s, 'officer@evm.com', 'Presiding', 'Officer', '01700000003', 'Female', '1990-07-20', 'NID1000000003', 'presiding_officer', 0, NOW(), 1, NULL),
        (103, 'voter1', %s, 'voter1@evm.com', 'Rahim', 'Uddin', '01700000004', 'Male', '1995-11-10', 'NID1000000004', 'voter', 0, NOW(), 1, NULL),
        (104, 'voter2', %s, 'voter2@evm.com', 'Fatema', 'Begum', '01700000005', 'Female', '1998-05-25', 'NID1000000005', 'voter', 0, NOW(), 1, NULL)
        """,
        (seed_hash, seed_hash, seed_hash, seed_hash, seed_hash),
    )


def run_migration(seed: bool = False) -> None:
    print(f"Connecting to MySQL database '{config.DB_NAME}' at {config.DB_HOST}:{config.DB_PORT}...")
    conn = _connect_mysql()
    cursor = conn.cursor()
    try:
        for table_name, ddl in TABLE_DDL:
            cursor.execute(ddl)
            print(f"  [OK] Table verified: {table_name}")

        if not _column_exists(cursor, config.DB_NAME, "elections", "description"):
            cursor.execute("ALTER TABLE `elections` ADD COLUMN `description` TEXT NULL AFTER `title`")
            print("  [MIGRATED] Added missing column: elections.description")

        if not _column_exists(cursor, config.DB_NAME, "users", "photo"):
            cursor.execute("ALTER TABLE `users` ADD COLUMN `photo` varchar(255) DEFAULT NULL")
            print("  [MIGRATED] Added missing column: users.photo")

        if not _column_exists(cursor, config.DB_NAME, "candidates", "party"):
            cursor.execute("ALTER TABLE `candidates` ADD COLUMN `party` varchar(255) DEFAULT NULL")
            print("  [MIGRATED] Added missing column: candidates.party")

        if not _column_exists(cursor, config.DB_NAME, "candidates", "slogan"):
            cursor.execute("ALTER TABLE `candidates` ADD COLUMN `slogan` varchar(255) DEFAULT NULL")
            print("  [MIGRATED] Added missing column: candidates.slogan")

        if not _index_exists(cursor, config.DB_NAME, "votes", "unique_voter_election"):
            cursor.execute("ALTER TABLE `votes` ADD UNIQUE KEY `unique_voter_election` (`voter_id`, `election_id`)")
            print("  [MIGRATED] Added missing unique constraint: votes.unique_voter_election")

        if not _index_exists(cursor, config.DB_NAME, "candidates", "unique_candidate_election"):
            cursor.execute("ALTER TABLE `candidates` ADD UNIQUE KEY `unique_candidate_election` (`election_id`, `user_id`)")
            print("  [MIGRATED] Added missing unique constraint: candidates.unique_candidate_election")

        if seed:
            _insert_seed_data(cursor)
            print("  [SEED] Non-destructive INSERT IGNORE seed complete.")

        conn.commit()

        print("\nRow counts (existing data preserved):")
        for table_name, _ in TABLE_DDL:
            cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
            count = cursor.fetchone()[0]
            print(f"  - {table_name}: {count}")

        print("\nDatabase verification and migration completed successfully.")
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify and safely migrate EVM MySQL database.")
    parser.add_argument("--seed", action="store_true", help="Insert default seed records if not present.")
    args = parser.parse_args()

    try:
        run_migration(seed=args.seed)
    except Exception as exc:
        print(f"Database migration failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
