-- Initialize Urban Civic Issue Prioritization System Database
-- This script sets up the initial database structure and extensions

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "postgis";
CREATE EXTENSION IF NOT EXISTS "postgis_topology";

-- Create database user if not exists (handled by Docker environment)
-- The main tables will be created by SQLAlchemy models

-- Create indexes for better performance
-- These will be created after tables are initialized by the application

-- Insert initial data
-- This will be handled by the application initialization