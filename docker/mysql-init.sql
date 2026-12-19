-- Runs once, when the MySQL volume is first created.
-- The test database is separate, and the app user may use any retail_sales* database.
CREATE DATABASE IF NOT EXISTS retail_sales_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON `retail\_sales%`.* TO 'retail_app'@'%';
FLUSH PRIVILEGES;
