-- Seed Admin User and Default Plugin Settings for SRO App V2
-- This script creates an admin user and default plugin settings

-- Create admin user
INSERT INTO users (id, email, username, password_hash, full_name, is_active, is_superuser, onboarding_completed, created_at)
VALUES (
    gen_random_uuid(),
    'admin@sro.app',
    'admin',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5NU7BqCqVHq6S',  -- bcrypt hash of 'Admin@123456'
    'System Administrator',
    true,
    true,
    true,
    NOW()
) ON CONFLICT (email) DO NOTHING;

-- Get the admin user ID (for use in plugin settings)
DO $$
DECLARE
    admin_user_id UUID;
BEGIN
    SELECT id INTO admin_user_id FROM users WHERE email = 'admin@sro.app';
    
    -- Insert default plugin settings for KRU
    INSERT INTO user_plugin_settings (user_id, plugin_type, is_enabled, is_default, provider, model, base_url)
    VALUES (
        admin_user_id,
        'kru',
        true,
        true,
        'ollama',
        'llama3.2:3b',
        'http://host.docker.internal:11434'
    ) ON CONFLICT (user_id, plugin_type) DO NOTHING;
    
    -- Insert default plugin settings for Paper
    INSERT INTO user_plugin_settings (user_id, plugin_type, is_enabled, is_default, provider, model, base_url)
    VALUES (
        admin_user_id,
        'paper',
        true,
        false,
        'ollama',
        'llama3.2:3b',
        'http://host.docker.internal:11434'
    ) ON CONFLICT (user_id, plugin_type) DO NOTHING;
    
    RAISE NOTICE 'Admin user and plugin settings seeded successfully';
END $$;
