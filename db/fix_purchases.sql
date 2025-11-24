-- Fix Purchases table structure
-- This script adds the missing 'pid' column if it doesn't exist

-- Check if pid column exists, if not add it
DO $$
BEGIN
    -- Check if the column exists
    IF NOT EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_name = 'purchases' 
        AND column_name = 'pid'
    ) THEN
        -- Add the pid column
        ALTER TABLE purchases ADD COLUMN pid INT;
        
        -- If there's existing data, we might need to set a default or migrate data
        -- For now, we'll set it to reference Products(id) with a foreign key constraint
        -- But first, let's check if there's a product_id column we can use
        IF EXISTS (
            SELECT 1 
            FROM information_schema.columns 
            WHERE table_name = 'purchases' 
            AND column_name = 'product_id'
        ) THEN
            -- Copy data from product_id to pid
            UPDATE purchases SET pid = product_id WHERE pid IS NULL;
            -- Drop product_id if it exists
            ALTER TABLE purchases DROP COLUMN IF EXISTS product_id;
        END IF;
        
        -- Add foreign key constraint
        ALTER TABLE purchases 
        ADD CONSTRAINT purchases_pid_fkey 
        FOREIGN KEY (pid) REFERENCES products(id);
        
        -- Make it NOT NULL after setting values
        ALTER TABLE purchases ALTER COLUMN pid SET NOT NULL;
        
        RAISE NOTICE 'Added pid column to purchases table';
    ELSE
        RAISE NOTICE 'pid column already exists in purchases table';
    END IF;
END $$;

