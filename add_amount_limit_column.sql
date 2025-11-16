-- SQL script to add amount_limit column to workflow_workflowstep table
-- Run this in your PostgreSQL database

ALTER TABLE workflow_workflowstep 
ADD COLUMN amount_limit NUMERIC(15, 2) NULL;

COMMENT ON COLUMN workflow_workflowstep.amount_limit IS 'Montant minimum du bon de commande pour que cette étape soit requise. Laissez vide pour que l''étape soit toujours requise.';

