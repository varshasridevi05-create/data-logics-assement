-- Service Ticket Management System Database Schema
-- Compatible with MySQL 8+ (safe to re-run in MySQL Workbench)

CREATE DATABASE IF NOT EXISTS service_ticket_db;
USE service_ticket_db;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('Customer', 'Admin') NOT NULL DEFAULT 'Customer',
    is_master_admin BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tickets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    assigned_to_id INT NULL,
    customer_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL,
    subject VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    priority ENUM('Low', 'Medium', 'High') NOT NULL DEFAULT 'Medium',
    status ENUM('Open', 'In Progress', 'Closed') NOT NULL DEFAULT 'Open',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_tickets_user_id (user_id),
    INDEX idx_tickets_assigned_to (assigned_to_id),
    INDEX idx_tickets_status (status),
    INDEX idx_tickets_priority (priority),
    CONSTRAINT fk_tickets_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_tickets_assignee
        FOREIGN KEY (assigned_to_id) REFERENCES users(id)
        ON DELETE SET NULL
);
