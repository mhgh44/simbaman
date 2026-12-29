DO $$
BEGIN
 IF NOT EXISTS (SELECT FROM workspace w CROSS JOIN arc.snapshot v WHERE w.id=1 AND w.body::jsonb=v.value)
 THEN RAISE EXCEPTION 'workspace parity'; END IF;
 IF EXISTS(SELECT FROM entities e LEFT JOIN arc.objects o ON o.kind=e.kind AND o.scope='' AND o.id=e.id WHERE o.id IS NULL OR o.deleted_at IS NOT NULL OR e.payload->>'id' IS DISTINCT FROM e.id OR e.payload->>'title' IS DISTINCT FROM e.title)
 THEN RAISE EXCEPTION 'identity mismatch'; END IF;
 IF EXISTS(SELECT FROM sheet_records r LEFT JOIN entities e ON e.kind='sheets' AND e.id=r.sheet WHERE e.id IS NULL OR coalesce(e.payload->'rowIds'->>(r.ordinal-1),'r'||(r.ordinal-1)) IS DISTINCT FROM r.row_key)
 THEN RAISE EXCEPTION 'sheet record mismatch'; END IF;
 IF EXISTS(SELECT FROM sheet_fields f LEFT JOIN entities e ON e.kind='sheets' AND e.id=f.sheet WHERE e.id IS NULL OR coalesce(e.payload->'colIds'->>(f.ordinal-1),'c'||(f.ordinal-1)) IS DISTINCT FROM f.field_key OR e.payload->'cols'->>(f.ordinal-1) IS DISTINCT FROM f.label)
 THEN RAISE EXCEPTION 'field mismatch'; END IF;
 IF EXISTS(SELECT FROM (SELECT * FROM entities WHERE kind='tasks') e FULL JOIN task_index t USING(id) WHERE t.id IS NULL OR e.id IS NULL OR
 (t.assignee,t.status,t.priority,t.due,t.project,t.document,t.sheet) IS DISTINCT FROM
 ((payload->>'uid')::bigint,(payload->>'state')::int,(payload->>'level')::int,nullif(payload->>'due','')::date,nullif(payload->>'project','')::bigint,nullif(payload->>'doc',''),nullif(payload->>'sheet','')))
 THEN RAISE EXCEPTION 'task index mismatch'; END IF;
END $$;
INSERT INTO arc.migrations(version,phase) VALUES (3,'reconcile') ON CONFLICT DO NOTHING;
