-- MariaDB dump 10.19  Distrib 10.11.16-MariaDB, for Win64 (AMD64)
-- Host: localhost    Database: voting_db

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;


--
-- Table structure for table `addresses`
--

DROP TABLE IF EXISTS `addresses`;
CREATE TABLE `addresses` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `division` varchar(100) NOT NULL,
  `district` varchar(100) NOT NULL,
  `city` varchar(100) DEFAULT NULL,
  `village` varchar(100) DEFAULT NULL,
  `other_address_details` text DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=25 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `addresses` VALUES
(1,'Dhaka','Dhaka','Dhaka','Gulshan','Road 12, House 45'),
(2,'Dhaka','Dhaka','Dhaka','Banani','Block C, Road 8'),
(3,'Dhaka','Dhaka','Dhaka','Dhanmondi','Road 27, House 15'),
(4,'Dhaka','Gazipur','Gazipur','Konabari','Near Police Station'),
(5,'Dhaka','Narayanganj','Narayanganj','Bandar','River View Area'),
(6,'Chittagong','Chittagong','Chittagong','Agrabad','Commercial Area'),
(7,'Chittagong','Chittagong','Chittagong','Pahartali','Railway Colony'),
(8,'Chittagong','Cox\'s Bazar','Cox\'s Bazar','Kolatoli','Beach Road'),
(9,'Chittagong','Comilla','Comilla','Kandirpar','Central Area'),
(10,'Rajshahi','Rajshahi','Rajshahi','Boalia','University Area'),
(11,'Rajshahi','Bogra','Bogra','Sherpur','Main Road'),
(12,'Rajshahi','Pabna','Pabna','Ishwardi','Railgate Area'),
(13,'Khulna','Khulna','Khulna','Sonadanga','Bus Terminal Area'),
(14,'Khulna','Satkhira','Satkhira','Kaliganj','Border Area'),
(15,'Khulna','Bagerhat','Bagerhat','Mongla','Port Area'),
(16,'Sylhet','Sylhet','Sylhet','Mirabazar','Tea Garden Area'),
(17,'Sylhet','Moulvibazar','Moulvibazar','Sreemangal','Tea Capital'),
(18,'Sylhet','Habiganj','Habiganj','Madhabpur','Lake View'),
(19,'Barisal','Barisal','Barisal','Nattullabad','River Side'),
(20,'Barisal','Pirojpur','Pirojpur','Nazirpur','Agricultural Zone'),
(21,'Rangpur','Rangpur','Rangpur','Carmichael','College Road'),
(22,'Rangpur','Dinajpur','Dinajpur','Parbatipur','Railway Junction'),
(23,'Mymensingh','Mymensingh','Mymensingh','Trishal','Educational Area'),
(24,'Mymensingh','Netrokona','Netrokona','Kendua','Rural Area');

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
CREATE TABLE `users` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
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
  `address_id` int(11) DEFAULT NULL,
  `photo` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`),
  UNIQUE KEY `username_unique` (`username`),
  UNIQUE KEY `email` (`email`),
  UNIQUE KEY `nid` (`nid`),
  UNIQUE KEY `phone` (`phone`),
  UNIQUE KEY `phone_unique` (`phone`),
  UNIQUE KEY `nid_unique` (`nid`),
  KEY `address_id` (`address_id`),
  CONSTRAINT `users_ibfk_1` FOREIGN KEY (`address_id`) REFERENCES `addresses` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=107 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `users` VALUES
(1,'test','pbkdf2:sha256:1000000$knHkleCABJH1JJbx$58cdba73700ce1782938954125ee3a3b8dec560b483b3bcc46f7fcb45f7099d6','test@gmail.com','test','user',NULL,'Male',NULL,'1234567890','voter',0,'2025-08-30 14:06:11',NULL,NULL),
(3,'werrte','pbkdf2:sha256:1000000$IYI8YCvDGnOGGVU0$a97bcf1004765b048fbc50c291595b18d899d7e8151b187d479dd5fb8e2eecf0','er@g.com','wer','rew','23534','Male','2025-08-20','74433','voter',0,'2025-08-30 19:17:43',NULL,NULL),
(4,'rwer','pbkdf2:sha256:1000000$fLfXYNRO3gzQUNVt$16ccfbdaf431463626ef4c60aceb3380f963fbdb27a901c3d71c4b3148ed3d3d','tesrf@g.com','wrer','rwer','435345','Female','2025-08-24','634534','voter',0,'2025-08-30 19:35:51',NULL,NULL),
(5,'test1','pbkdf2:sha256:1000000$0vvWoGBhef59eQGO$5ede31241dc74bc42e302956cad316ec6023f562fba1ce5c1aa22561d8bafba2','test1@gmail.com','test','test','2434343','Female','2025-08-03','123456','voter',0,'2025-08-30 19:52:52',NULL,NULL),
(6,'test3','pbkdf2:sha256:1000000$j8IfW9qamo9E7um8$d80b1d031b79c40ca015fa9963a3338427c4f6681363f64ac53fff01f81c7c24','test3@g.com','rest','tests','324344','Female','2025-08-19','97456345','presiding_officer',0,'2025-08-30 21:11:04',NULL,NULL),
(7,'yretre','pbkdf2:sha256:1000000$ScJgqpKw0n1xOgrL$d611b80495a689c9ade2a3ae7bfa5166440b8fb375f66d928a9e38a4282e6b3c','test4@g.com','werer','rwere','ertr','Female','2025-08-20','86756','voter',0,'2025-08-30 23:05:44',NULL,NULL),
(100,'superadmin','pbkdf2:sha256:1000000$RRgJWwiDR7e7yc6w$5a344ebe93ef013de83dffaeea997bb42caa39d3f22c298514bb30517fc4ebba','superadmin@evm.com','Super','Administrator','01700000001','Male','1985-01-01','NID1000000001','super_admin',0,'2026-11-23 13:21:46',1,NULL),
(101,'admin','pbkdf2:sha256:1000000$RRgJWwiDR7e7yc6w$5a344ebe93ef013de83dffaeea997bb42caa39d3f22c298514bb30517fc4ebba','admin@evm.com','System','Admin','01700000002','Male','1988-03-15','NID1000000002','admin',0,'2026-11-23 13:21:46',1,NULL),
(102,'officer','pbkdf2:sha256:1000000$RRgJWwiDR7e7yc6w$5a344ebe93ef013de83dffaeea997bb42caa39d3f22c298514bb30517fc4ebba','officer@evm.com','Presiding','Officer','01700000003','Female','1990-07-20','NID1000000003','presiding_officer',0,'2026-11-23 13:21:46',1,NULL),
(103,'voter1','pbkdf2:sha256:1000000$RRgJWwiDR7e7yc6w$5a344ebe93ef013de83dffaeea997bb42caa39d3f22c298514bb30517fc4ebba','voter1@evm.com','Rahim','Uddin','01700000004','Male','1995-11-10','NID1000000004','voter',0,'2026-11-23 13:21:46',1,NULL),
(104,'voter2','pbkdf2:sha256:1000000$RRgJWwiDR7e7yc6w$5a344ebe93ef013de83dffaeea997bb42caa39d3f22c298514bb30517fc4ebba','voter2@evm.com','Fatema','Begum','01700000005','Female','1998-05-25','NID1000000005','voter',0,'2026-11-23 13:21:46',1,NULL),
(105,'candidate_tariq','pbkdf2:sha256:1000000$RRgJWwiDR7e7yc6w$5a344ebe93ef013de83dffaeea997bb42caa39d3f22c298514bb30517fc4ebba','tariq@evm.com','Tariqul','Islam','01700000006','Male','1982-04-12','NID1000000006','voter',0,'2026-11-23 13:21:46',1,NULL),
(106,'candidate_salma','pbkdf2:sha256:1000000$RRgJWwiDR7e7yc6w$5a344ebe93ef013de83dffaeea997bb42caa39d3f22c298514bb30517fc4ebba','salma@evm.com','Salma','Khatun','01700000007','Female','1987-09-18','NID1000000007','voter',0,'2026-11-23 13:21:46',1,NULL);

--
-- Table structure for table `elections`
--

DROP TABLE IF EXISTS `elections`;
CREATE TABLE `elections` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `title` varchar(255) NOT NULL,
  `description` text DEFAULT NULL,
  `address_id` int(11) NOT NULL,
  `start_date` datetime NOT NULL,
  `end_date` datetime NOT NULL,
  `is_active` tinyint(1) DEFAULT 0,
  PRIMARY KEY (`id`),
  KEY `address_id` (`address_id`),
  CONSTRAINT `elections_ibfk_1` FOREIGN KEY (`address_id`) REFERENCES `addresses` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `elections` VALUES
(1,'Student Council Election',NULL,1,'2025-09-11 10:00:00','2025-09-30 09:12:17',1),
(2,'General Election 2025',NULL,1,'2025-09-06 16:25:00','2025-09-06 15:30:00',0),
(3,'General Election 2025',NULL,24,'2025-09-06 16:42:00','2025-09-13 17:42:00',0),
(4,'General Election 2025',NULL,22,'2025-09-06 11:29:00','2025-09-26 13:30:00',0),
(10,'National Parliamentary Election 2026','General parliamentary election for constituency representation. Verified voters are eligible to cast one vote for their nominated candidate.',1,'2026-11-22 13:21:46','2026-12-23 13:21:46',1);

--
-- Table structure for table `candidates`
--

DROP TABLE IF EXISTS `candidates`;
CREATE TABLE `candidates` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `election_id` int(11) NOT NULL,
  `user_id` int(11) NOT NULL,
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
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `candidates` VALUES
(2,3,6,NULL,'nub.png','x','dfsd'),
(10,10,105,'Committed to technological innovation, economic growth, and transparent governance.','parrot.png','Progressive Democratic Front','Empowerment through Integrity'),
(11,10,106,'Championing social welfare, quality healthcare, and educational reforms for all.','nub.png','National Peoples Alliance','Together for a Brighter Future');

--
-- Table structure for table `votes`
--

DROP TABLE IF EXISTS `votes`;
CREATE TABLE `votes` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `voter_id` int(11) NOT NULL,
  `election_id` int(11) NOT NULL,
  `candidate_id` int(11) NOT NULL,
  `timestamp` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_voter_election` (`voter_id`,`election_id`),
  KEY `voter_id` (`voter_id`),
  KEY `election_id` (`election_id`),
  KEY `candidate_id` (`candidate_id`),
  CONSTRAINT `votes_ibfk_1` FOREIGN KEY (`voter_id`) REFERENCES `users` (`id`),
  CONSTRAINT `votes_ibfk_2` FOREIGN KEY (`election_id`) REFERENCES `elections` (`id`),
  CONSTRAINT `votes_ibfk_3` FOREIGN KEY (`candidate_id`) REFERENCES `candidates` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;
/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;
