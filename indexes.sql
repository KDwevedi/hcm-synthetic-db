CREATE INDEX ON boundary (parentcode);
CREATE INDEX ON household (addressid);
CREATE INDEX ON individual (addressid);
CREATE INDEX ON individual (familyname, givenname);
CREATE INDEX ON individual_identifier (individualid);
CREATE INDEX ON household_member (householdid);
CREATE INDEX ON household_member (individualid);
CREATE INDEX ON project_beneficiary (beneficiaryid);
CREATE INDEX ON project_beneficiary (projectid);
CREATE INDEX ON project_task (projectbeneficiaryid);
CREATE INDEX ON project_task (status);
CREATE INDEX ON project_task (actualstartdate);
CREATE INDEX ON project_task_resource (taskid);
CREATE INDEX ON side_effect (taskid);
CREATE INDEX ON referral (projectbeneficiaryid);
CREATE INDEX ON stock (facilityid, productvariantid);
CREATE INDEX ON pgr_service (servicecode, applicationstatus);
CREATE INDEX ON pgr_address (parentid);

-- One row per delivery visit, with the place it happened and the child it was for.
CREATE VIEW v_delivery AS
SELECT t.id AS task_id, t.status, (t.additionalfields->>'cycleIndex')::int AS cycle,
       to_timestamp(t.actualstartdate / 1000.0) AS delivered_at, r.quantity, r.isdelivered, r.reasonifnotdelivered,
       pv.sku, i.individualid, i.gender, i.dateofbirth, a.localitycode AS village_code, v.name AS village,
       l.code AS locality_code, d.code AS district_code, d.name AS district, p.code AS province_code, p.name AS province,
       u.username AS distributor
FROM project_task t
JOIN project_task_resource r ON r.taskid = t.id
JOIN product_variant pv ON pv.id = r.productvariantid
JOIN project_beneficiary b ON b.id = t.projectbeneficiaryid
JOIN individual i ON i.id = b.beneficiaryid
JOIN address a ON a.id = t.addressid
JOIN boundary v ON v.code = a.localitycode
JOIN boundary l ON l.code = v.parentcode
JOIN boundary d ON d.code = l.parentcode
JOIN boundary p ON p.code = d.parentcode
LEFT JOIN hcm_user u ON u.uuid::text = t.createdby;

ANALYZE;
