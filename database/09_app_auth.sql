USE supply_chain_g3_workspaces;

CREATE TABLE app_user (
    user_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(32) NOT NULL UNIQUE,
    password_hash CHAR(97) NOT NULL,
    failed_attempts INT UNSIGNED NOT NULL DEFAULT 0,
    retry_after DATETIME NULL
) ENGINE = InnoDB;

CREATE TABLE workspace_member (
    workspace_id BIGINT UNSIGNED NOT NULL,
    user_id INT UNSIGNED NOT NULL,
    role ENUM('admin', 'warehouse', 'procurement', 'logistics') NOT NULL,
    PRIMARY KEY (workspace_id, user_id),
    FOREIGN KEY (workspace_id) REFERENCES workspace (workspace_id),
    FOREIGN KEY (user_id) REFERENCES app_user (user_id)
) ENGINE = InnoDB;

CREATE TABLE app_session (
    token_hash BINARY(32) PRIMARY KEY,
    user_id INT UNSIGNED NOT NULL,
    workspace_id BIGINT UNSIGNED NOT NULL,
    expires_at DATETIME NOT NULL,
    INDEX idx_session_expiry (expires_at),
    FOREIGN KEY (workspace_id, user_id) REFERENCES workspace_member (workspace_id, user_id) ON DELETE CASCADE
) ENGINE = InnoDB;
