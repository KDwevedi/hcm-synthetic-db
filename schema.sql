-- Synthetic HCM SMC campaign (made-up country "Veloria", tenant vl). Times are epoch milliseconds, as in HCM.
-- Column order matches gen.py output.
\set audit 'createdby text, createdtime bigint, lastmodifiedby text, lastmodifiedtime bigint, rowversion int, isdeleted boolean, clientcreatedtime bigint, clientlastmodifiedtime bigint'

CREATE TABLE boundary (id uuid PRIMARY KEY, tenantid text, code text UNIQUE, name text, boundarytype text, parentcode text, createdtime bigint);
CREATE TABLE project (id uuid PRIMARY KEY, tenantid text, projectnumber text, name text, projecttypeid text, projecttype text,
  boundarycode text, parent uuid, startdate bigint, enddate bigint, additionaldetails jsonb, createdtime bigint);
CREATE TABLE product_variant (id uuid PRIMARY KEY, tenantid text, sku text, variation text, composition text, unit text, createdtime bigint);
CREATE TABLE facility (id text PRIMARY KEY, tenantid text, name text, usage text, storagecapacity int, boundarycode text, createdtime bigint);
CREATE TABLE hcm_user (uuid uuid PRIMARY KEY, tenantid text, username text, name text, mobilenumber text, role text, boundarycode text, createdtime bigint);
CREATE TABLE project_staff (id uuid PRIMARY KEY, tenantid text, projectid uuid, staffid uuid, startdate bigint, enddate bigint, createdtime bigint);
CREATE TABLE address (id uuid PRIMARY KEY, tenantid text, clientreferenceid uuid, doorno text, latitude double precision, longitude double precision,
  locationaccuracy double precision, type text, landmark text, city text, localitycode text, :audit);
CREATE TABLE household (id uuid PRIMARY KEY, tenantid text, clientreferenceid uuid, numberofmembers int, addressid uuid, householdtype text,
  additionaldetails jsonb, :audit);
CREATE TABLE individual (id uuid PRIMARY KEY, individualid text, clientreferenceid uuid, tenantid text, givenname text, familyname text,
  othernames text, dateofbirth date, gender text, mobilenumber text, altcontactnumber text, email text, addressid uuid, additionaldetails jsonb, :audit);
CREATE TABLE individual_identifier (id uuid PRIMARY KEY, tenantid text, individualid uuid, individualclientreferenceid uuid,
  identifiertype text, identifierid text, :audit);
CREATE TABLE household_member (id uuid PRIMARY KEY, tenantid text, householdid uuid, householdclientreferenceid uuid, individualid uuid,
  individualclientreferenceid uuid, isheadofhousehold boolean, clientreferenceid uuid, :audit);
CREATE TABLE project_beneficiary (id uuid PRIMARY KEY, tenantid text, projectid uuid, beneficiaryid uuid, beneficiaryclientreferenceid uuid,
  dateofregistration bigint, clientreferenceid uuid, tag text, :audit);
CREATE TABLE project_task (id uuid PRIMARY KEY, tenantid text, clientreferenceid uuid, projectid uuid, projectbeneficiaryid uuid,
  projectbeneficiaryclientreferenceid uuid, plannedstartdate bigint, plannedenddate bigint, actualstartdate bigint, actualenddate bigint,
  addressid uuid, status text, additionalfields jsonb, :audit);
CREATE TABLE project_task_resource (id uuid PRIMARY KEY, tenantid text, clientreferenceid uuid, taskid uuid, productvariantid uuid,
  quantity int, isdelivered boolean, reasonifnotdelivered text, deliverycomment text, :audit);
CREATE TABLE side_effect (id uuid PRIMARY KEY, tenantid text, clientreferenceid uuid, taskid uuid, taskclientreferenceid uuid,
  symptomcount int, symptoms jsonb, :audit);
CREATE TABLE referral (id uuid PRIMARY KEY, tenantid text, clientreferenceid uuid, projectid uuid, projectbeneficiaryid uuid,
  projectbeneficiaryclientreferenceid uuid, referrerid uuid, referrertype text, recipientid text, recipienttype text, reason text, :audit);
CREATE TABLE stock (id uuid PRIMARY KEY, tenantid text, clientreferenceid uuid, facilityid text, productvariantid uuid, quantity int,
  referenceid text, referenceidtype text, transactiontype text, transactionreason text, transactingpartyid text, transactingpartytype text,
  waybillnumber text, senderid text, sendertype text, receiverid text, receivertype text, dateofentry bigint, :audit);
CREATE TABLE pgr_service (id uuid PRIMARY KEY, tenantid text, servicecode text, servicerequestid text, description text, accountid uuid,
  additionaldetails jsonb, applicationstatus text, rating int, source text, createdby uuid, createdtime bigint, lastmodifiedby uuid, lastmodifiedtime bigint);
CREATE TABLE pgr_address (id uuid PRIMARY KEY, tenantid text, parentid uuid, village text, villagecode text, localitycode text,
  districtcode text, provincecode text, country text, latitude double precision, longitude double precision, createdby uuid, createdtime bigint);
-- Ground truth for dedupe work: each row is a person registered twice. Not part of HCM.
CREATE TABLE truth_duplicate_individual (duplicate_individual_id uuid PRIMARY KEY, original_individual_id uuid, changed_fields text);
