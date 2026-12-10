# hcm-synthetic-db

Postgres 17 with a made-up HCM campaign already loaded. Every place, person, phone number and figure is invented.

The campaign is a seasonal malaria chemoprevention (SMC) round in a fictional country, "Veloria" (tenant `vl`).
It has 4 monthly cycles from July to September 2026. The boundaries go country → 6 provinces → 30 districts →
180 localities → 1,440 villages.

```sh
docker run -d --name hcm -p 5432:5432 ghcr.io/kdwevedi/hcm-synthetic-db:latest
psql postgresql://hcm:hcm@localhost:5432/hcm -c "select status, count(*) from project_task group by 1 order by 2 desc"
```

The image runs natively on `linux/amd64` and `linux/arm64` (Apple Silicon), so you don't need `--platform` or Rosetta.

The database is ready as soon as the container starts. Nothing is loaded at startup.

| Login | Password | Access |
|---|---|---|
| `hcm` | `hcm` | read-only |
| `postgres` | `postgres` | superuser |

These logins are public, so don't expose the port to the internet.

## Tables

The tables follow HCM's own (household, individual, project_task, and so on). Times are epoch milliseconds, as in HCM.

| Table | Rows (approx.) | What |
|---|---|---|
| boundary | 1.7k | country → province → district → locality → village, linked by `parentcode` |
| project | 31 | one campaign, plus one child project per district |
| product_variant | 2 | SPAQ 1 (3–11 months), SPAQ 2 (12–59 months) |
| facility | 216 | provincial and district stores, health facilities |
| hcm_user, project_staff | 3.3k | distributors, supervisors, warehouse managers |
| household, address | 41k | one address per household, with GPS |
| individual | 161k | everyone in each household; adult birth dates are often estimated (1 January) |
| individual_identifier | 28k | national ID for about a third of the adults |
| household_member | 159k | household ↔ individual, with the head of household |
| project_beneficiary | 36k | children aged 3–59 months registered for SMC |
| project_task, project_task_resource | 117k each | one visit per child per cycle: status, dose given or the reason it wasn't |
| side_effect, referral | 1.2k, 1.4k | follow-ups after a dose |
| stock | 143k | stock moving from province to district to facility to distributor, with returns and losses |
| pgr_service, pgr_address | 3.5k | complaints raised during the campaign (sync, stock, payments, and others) |
| truth_duplicate_individual | 1.9k | **not HCM**: the answer key for planted duplicates (see below) |

The `v_delivery` view gives one row per visit, joined to the child, the village up to the province, and the distributor.

## Planted duplicates (for dedupe work)

About 1.2% of people were registered a second time. The second record usually has a misspelled name, a shifted
birth date or a new phone number, and sometimes the same national ID. `truth_duplicate_individual` maps each
duplicate to its original and lists which fields were changed.

## Raw files

The same data is in the image as gzipped tab-separated files (Postgres COPY format), with `schema.sql`:

```sh
docker create --name hcm-files ghcr.io/kdwevedi/hcm-synthetic-db:latest && docker cp hcm-files:/data ./hcm-data && docker rm hcm-files
```

## Rebuild

`gen.py` is deterministic. Pass a different size with `--build-arg HOUSEHOLDS=…`:
42,000 households (the default) gives about 320 MB of raw data and a 323 MB database.

```sh
docker build -t hcm-synthetic-db .
```

For both platforms at once (needs a buildx builder with the docker-container driver):

```sh
docker buildx build --platform linux/amd64,linux/arm64 --provenance=false --sbom=false -t <your-registry>/hcm-synthetic-db --push .
```

The data is generated and loaded on the build machine's own platform. The arm64 image only copies the finished Postgres data folder, so no emulation is needed.
