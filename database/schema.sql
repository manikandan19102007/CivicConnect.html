-- CivicConnect Relational Database Schema Reference (SQLite / PostgreSQL compatible)

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(160) NOT NULL UNIQUE,
    mobile VARCHAR(20) NOT NULL UNIQUE,
    password_hash VARCHAR(256) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'citizen',
    is_active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME
);

CREATE TABLE IF NOT EXISTS administrators (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(100) NOT NULL DEFAULT 'Municipal Operations Admin',
    department_scope VARCHAR(100) NOT NULL DEFAULT 'All Departments',
    can_modify_website BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME
);

CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(120) NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    sla_hours INTEGER NOT NULL DEFAULT 48,
    created_at DATETIME
);

CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_code VARCHAR(32) NOT NULL UNIQUE,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    citizen_name VARCHAR(120) NOT NULL,
    citizen_email VARCHAR(160) NOT NULL,
    citizen_mobile VARCHAR(20) NOT NULL,
    category VARCHAR(100) NOT NULL,
    title VARCHAR(160) NOT NULL,
    description TEXT NOT NULL,
    city VARCHAR(100) NOT NULL,
    area VARCHAR(120) NOT NULL,
    location VARCHAR(255) NOT NULL,
    latitude REAL,
    longitude REAL,
    priority VARCHAR(20) NOT NULL DEFAULT 'Medium',
    status VARCHAR(30) NOT NULL DEFAULT 'Submitted',
    department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL,
    assigned_department VARCHAR(120) NOT NULL DEFAULT 'Public Works',
    image_url VARCHAR(500) NOT NULL DEFAULT '',
    admin_remarks TEXT NOT NULL DEFAULT '',
    ai_summary TEXT NOT NULL DEFAULT '',
    ai_suggested_category VARCHAR(100) NOT NULL DEFAULT '',
    ai_suggested_priority VARCHAR(20) NOT NULL DEFAULT '',
    created_at DATETIME,
    updated_at DATETIME
);

CREATE TABLE IF NOT EXISTS complaint_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_id INTEGER NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    status VARCHAR(30) NOT NULL,
    remarks TEXT NOT NULL DEFAULT '',
    changed_by VARCHAR(120) NOT NULL DEFAULT 'System',
    created_at DATETIME
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    complaint_code VARCHAR(32) NOT NULL,
    title VARCHAR(160) NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT 0,
    created_at DATETIME
);

CREATE TABLE IF NOT EXISTS ai_conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id VARCHAR(80) NOT NULL,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    language VARCHAR(20) NOT NULL DEFAULT 'en',
    tool_used VARCHAR(80) NOT NULL DEFAULT '',
    action_preview_json TEXT NOT NULL DEFAULT '',
    created_at DATETIME
);

CREATE TABLE IF NOT EXISTS site_config (
    id INTEGER PRIMARY KEY,
    config_json TEXT NOT NULL,
    updated_by VARCHAR(120) NOT NULL DEFAULT 'System',
    updated_at DATETIME
);

CREATE TABLE IF NOT EXISTS site_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version_number INTEGER NOT NULL,
    config_json TEXT NOT NULL,
    change_summary VARCHAR(255) NOT NULL,
    changed_by VARCHAR(120) NOT NULL,
    created_at DATETIME
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_user_id INTEGER,
    actor_email VARCHAR(160) NOT NULL DEFAULT 'anonymous',
    action VARCHAR(100) NOT NULL,
    target VARCHAR(160) NOT NULL DEFAULT '',
    details TEXT NOT NULL DEFAULT '',
    ip_address VARCHAR(64) NOT NULL DEFAULT '',
    created_at DATETIME
);
