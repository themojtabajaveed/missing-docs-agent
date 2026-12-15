-- 0012 the issuer field (v4.1, decision A). The business that ISSUED a document is now read as its own field, beside addressed_to (who it is
-- addressed or billed to), so a document the client issued can be told apart from one addressed to the client (src/requirements/direction.py).
-- The new field is a text field with the same rules as counterparty and addressed_to: no date, no amount; a reviewer confirms, corrects or
-- clears it like any other field. A prompt version may be written 'v4.1'. Nothing else changes: no status, guard, grant or policy is altered.
ALTER TABLE mda.extraction_fields DROP CONSTRAINT extraction_fields_name_check;
ALTER TABLE mda.extraction_fields ADD CONSTRAINT extraction_fields_name_check CHECK (name IN ('document_date','total','counterparty','issuer','addressed_to','period_start','period_end'));
ALTER TABLE mda.extraction_fields DROP CONSTRAINT extraction_fields_check5;
ALTER TABLE mda.extraction_fields ADD CONSTRAINT extraction_fields_check5 CHECK (name NOT IN ('counterparty','issuer','addressed_to') OR (value_date IS NULL AND value_amount IS NULL));
ALTER TABLE mda.field_reviews DROP CONSTRAINT field_reviews_field_check;
ALTER TABLE mda.field_reviews ADD CONSTRAINT field_reviews_field_check CHECK (field IN ('document_date','total','counterparty','issuer','addressed_to','period_start','period_end'));

-- A prompt version may now carry a minor number ('v4.1'); the pattern is otherwise unchanged (still 'v' and digits, nothing else).
ALTER TABLE mda.model_configs DROP CONSTRAINT model_configs_prompt_version_check;
ALTER TABLE mda.model_configs ADD CONSTRAINT model_configs_prompt_version_check CHECK (prompt_version ~ '^v[0-9]{1,3}(\.[0-9]{1,3})?$');
ALTER TABLE mda.extraction_results DROP CONSTRAINT extraction_results_prompt_version_check;
ALTER TABLE mda.extraction_results ADD CONSTRAINT extraction_results_prompt_version_check CHECK (prompt_version IS NULL OR prompt_version ~ '^v[0-9]{1,3}(\.[0-9]{1,3})?$');

-- review_extraction: one change per field, so up to 7 changes now; issuer, like the other text fields, needs a text value to be confirmed.
-- Replaced as its owner, mda_review (exactly as 0007 handed it over), which keeps SECURITY DEFINER and the EXECUTE grants made in 0007.
GRANT CREATE ON SCHEMA mda TO mda_review;
SET LOCAL ROLE mda_review;
CREATE OR REPLACE FUNCTION mda.review_extraction(p_upload uuid, p_version integer, p_changes jsonb, p_reason text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, mda AS $$
DECLARE tid uuid := mda.current_tenant_id(); r record; c jsonb; f mda.extraction_fields; fld text; act text; nd date; na numeric; nc text; nt text;
        oldv jsonb; newv jsonb; open_left integer; seen text[] := '{}';
BEGIN
  IF tid IS NULL OR mda.actor_role(tid) IS NULL OR mda.actor_role(tid) NOT IN ('admin','reviewer') THEN
    RAISE EXCEPTION 'only a reviewer or an admin can review an extraction' USING ERRCODE = '42501';
  END IF;
  IF p_reason IS NULL OR length(btrim(p_reason)) NOT BETWEEN 3 AND 500 THEN RAISE EXCEPTION 'a reason of 3 to 500 characters is required' USING ERRCODE = '22023'; END IF;
  IF jsonb_typeof(p_changes) <> 'array' OR jsonb_array_length(p_changes) NOT BETWEEN 1 AND 7 THEN RAISE EXCEPTION 'between 1 and 7 changes' USING ERRCODE = '22023'; END IF;
  SELECT x.state, x.version INTO r FROM mda.extraction_results x WHERE x.tenant_id = tid AND x.upload_id = p_upload FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'no extraction for this document' USING ERRCODE = 'P0002'; END IF;
  IF r.state NOT IN ('extracted','needs_review','reviewed') THEN RAISE EXCEPTION 'this extraction cannot be reviewed yet (state %)', r.state USING ERRCODE = '55000'; END IF;
  IF r.version <> p_version THEN RAISE EXCEPTION 'the extraction changed since you loaded it (version % now, % sent)', r.version, p_version USING ERRCODE = '40001'; END IF;
  FOR c IN SELECT * FROM jsonb_array_elements(p_changes) LOOP
    fld := c ->> 'field'; act := c ->> 'action';
    IF fld IS NULL OR fld = ANY (seen) THEN RAISE EXCEPTION 'each field once per review' USING ERRCODE = '22023'; END IF;
    seen := seen || fld;
    SELECT * INTO f FROM mda.extraction_fields x WHERE x.tenant_id = tid AND x.upload_id = p_upload AND x.name = fld FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'unknown field %', fld USING ERRCODE = '22023'; END IF;
    IF (SELECT count(*) FROM jsonb_object_keys(c)) > 4 THEN RAISE EXCEPTION 'unexpected keys in a change' USING ERRCODE = '22023'; END IF;
    oldv := jsonb_build_object('status', f.status, 'date', f.value_date, 'amount', f.value_amount, 'currency', f.currency, 'text', f.value_text);
    nd := f.value_date; na := f.value_amount; nc := f.currency; nt := f.value_text;
    IF act = 'confirm' THEN
      IF f.status = 'absent' THEN RAISE EXCEPTION 'nothing to confirm in %', fld USING ERRCODE = '22023'; END IF;
      IF (fld IN ('document_date','period_start','period_end') AND nd IS NULL) OR (fld = 'total' AND (na IS NULL OR nc IS NULL)) OR (fld IN ('counterparty','issuer','addressed_to') AND nt IS NULL) THEN
        RAISE EXCEPTION '% has no complete value to confirm: correct it instead', fld USING ERRCODE = '22023';
      END IF;
    ELSIF act = 'correct' THEN
      IF fld IN ('document_date','period_start','period_end') THEN
        IF c ->> 'date' IS NULL OR (c ->> 'date') !~ '^\d{4}-\d{2}-\d{2}$' THEN RAISE EXCEPTION '% needs "date": YYYY-MM-DD', fld USING ERRCODE = '22023'; END IF;
        nd := (c ->> 'date')::date;
      ELSIF fld = 'total' THEN
        IF c ->> 'amount' IS NULL OR (c ->> 'amount') !~ '^-?\d{1,13}(\.\d{1,4})?$' OR c ->> 'currency' IS NULL OR (c ->> 'currency') !~ '^[A-Z]{3}$' THEN
          RAISE EXCEPTION 'total needs "amount" (a decimal as text) and "currency" (three capital letters)' USING ERRCODE = '22023';
        END IF;
        na := (c ->> 'amount')::numeric; nc := c ->> 'currency';
      ELSE
        IF c ->> 'text' IS NULL OR length(btrim(c ->> 'text')) NOT BETWEEN 1 AND 200 OR (c ->> 'text') ~ '[[:cntrl:]]' THEN RAISE EXCEPTION '% needs "text" of 1 to 200 characters', fld USING ERRCODE = '22023'; END IF;
        nt := btrim(c ->> 'text');
      END IF;
    ELSIF act = 'clear' THEN
      nd := NULL; na := NULL; nc := NULL; nt := NULL;
    ELSE RAISE EXCEPTION 'action must be confirm, correct or clear' USING ERRCODE = '22023';
    END IF;
    newv := jsonb_build_object('status', CASE WHEN act = 'confirm' THEN 'confirmed' ELSE 'corrected' END, 'date', nd, 'amount', na, 'currency', nc, 'text', nt);
    UPDATE mda.extraction_fields SET status = CASE WHEN act = 'confirm' THEN 'confirmed' ELSE 'corrected' END, source = 'reviewer',
           value_date = nd, value_amount = na, currency = nc, value_text = nt WHERE id = f.id;
    INSERT INTO mda.field_reviews (tenant_id, upload_id, field, action, old_value, new_value, reason, result_version)
    VALUES (tid, p_upload, fld, act, oldv, newv, btrim(p_reason), p_version);
  END LOOP;
  SELECT count(*) INTO open_left FROM mda.extraction_fields x WHERE x.tenant_id = tid AND x.upload_id = p_upload AND x.status = 'needs_review';
  UPDATE mda.extraction_results SET state = CASE WHEN open_left = 0 THEN 'reviewed' ELSE 'needs_review' END, version = p_version + 1
   WHERE tenant_id = tid AND upload_id = p_upload;
  RETURN p_version + 1;
END $$;
SET LOCAL ROLE mda_owner;
REVOKE CREATE ON SCHEMA mda FROM mda_review;
