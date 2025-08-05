-- Initialize TaskFlow database

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Set timezone
SET timezone = 'UTC';

-- Create indexes for performance
-- These will be created by Prisma migrations, but having them here as reference

-- Performance monitoring
DO $$
BEGIN
    RAISE NOTICE 'TaskFlow database initialized successfully!';
END $$;