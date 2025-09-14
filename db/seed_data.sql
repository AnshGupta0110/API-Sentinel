USE ecom_db;
INSERT IGNORE INTO users (username, password, role) VALUES ('admin', '$2b$12$EXAMPLEHASH', 'admin');
INSERT IGNORE INTO products (name, description, price, stock) VALUES
('Sample A', 'Demo A', 100.00, 20),
('Sample B', 'Demo B', 45.50, 50);