-- Website tables in the shared mobile-app MySQL database (astrotechwealth).
-- Apply once:  mysql -h <host> -P <port> -u <user> -p <db> < 001_web_tables.sql
-- Laravel owns every other table; the website only adds these `web_` tables.
-- Keep in sync with Backend/app/db/mysql.py.

CREATE TABLE IF NOT EXISTS `web_orders` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `order_id` varchar(64) NOT NULL COMMENT 'Razorpay order id',
  `user_id` bigint unsigned NOT NULL COMMENT 'users.id',
  `product` varchar(40) NOT NULL COMMENT 'bnn_report | varshphal_report | consultation',
  `amount` decimal(10,2) NOT NULL COMMENT 'INR, set by the server',
  `currency` varchar(8) NOT NULL DEFAULT 'INR',
  `status` varchar(20) NOT NULL DEFAULT 'created' COMMENT 'created | paid',
  `payment_id` varchar(64) DEFAULT NULL,
  `birth_details` json DEFAULT NULL,
  `delivery_email` varchar(255) DEFAULT NULL,
  `report_status` varchar(20) NOT NULL DEFAULT 'not_applicable'
    COMMENT 'not_applicable | pending | generating | ready | emailed | failed',
  `report_path` varchar(500) DEFAULT NULL,
  `report_error` text,
  `created_at` datetime NOT NULL,
  `updated_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `web_orders_order_id_unique` (`order_id`),
  KEY `web_orders_user_id_index` (`user_id`),
  KEY `web_orders_status_report_status_index` (`status`, `report_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `web_otp_codes` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `phone` varchar(32) NOT NULL COMMENT 'country code + number, digits only',
  `otp_hash` varchar(64) NOT NULL COMMENT 'HMAC-SHA256, never the OTP itself',
  `attempts` int NOT NULL DEFAULT 0,
  `expires_at` datetime NOT NULL,
  `consumed_at` datetime DEFAULT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `web_otp_codes_phone_index` (`phone`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `web_consultations` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `user_id` bigint unsigned NOT NULL COMMENT 'users.id',
  `details` json NOT NULL,
  `created_at` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `web_consultations_user_id_index` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
