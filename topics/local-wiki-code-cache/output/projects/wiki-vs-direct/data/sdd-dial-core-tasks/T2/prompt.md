## Why

A route upstream with `authType` other than `API_KEY` must carry a `key`. The config rebuild enforces this, but no
write surface does. A `PUT /v1/routes/...`, `/v1/admin/validate` or `/v1/admin/apply` of a route that breaks the rule
is accepted: the blob is written first, and only then does the in-memory update reject it. The caller gets a `500`
(or, through apply, `APPLIED`), the route is not served, and the stored blob is a leftover that the next rebuild
rejects: under `config.onInvalidEntity: abort` (the default) that rebuild fails and the pod does not start.

Issue #2123 hits this through the admin UI "Duplicate" action: the route GET never returns `upstreams[].key`, so the
copy is sent without a key and ends up in the state above. A caller should get a clear `422` and nothing stored.

## What Changes

- A route `PUT`, a `Route` entry in `/v1/admin/validate` and a `Route` entry in `/v1/admin/apply` (with or without
  `precheck`) are rejected before anything is written when an upstream declares an `authType` other than `API_KEY`
  and has no `key`. `PUT` answers `422` with `validationWarnings`; validate and apply report the entry `FAILED`.
- The check applies in every mode: `config.write.softValidation` and `config.onInvalidEntity` do not change it.
- **Behaviour change under `config.onInvalidEntity: skip`:** such a route used to be written and then recorded as
  invalid (`PUT` answered `200`, apply `APPLIED`); it is now refused. Under `abort` the `500` and the leftover blob go
  away.
- No new rule: the check is the one the rebuild already runs, so what a write admits and what the rebuild accepts
  stay equal for routes.

Out of scope:

- Making the admin UI Duplicate keep the upstream key. Core has no way to return a stored secret; that is a frontend
  concern.
- Removing leftover blobs that earlier releases already wrote.

## Requirements

# Spec Delta

## ADDED Requirements

### Requirement: Route upstream key on write
A route upstream whose `authType` is not `API_KEY` SHALL have a `key`. A route `PUT`, and a `Route` entry of
`/v1/admin/validate` or `/v1/admin/apply`, that breaks this SHALL be refused and write nothing. A `PUT` that replaces a
stored route and omits the key keeps the stored one (see Omitted secret preserved) and passes.

#### Scenario: Bearer route without a key
- **WHEN** an admin sends `PUT /v1/routes/platform/bearer-nokey` with `If-None-Match: *` and
  `upstreams: [{"endpoint": "http://localhost:7001", "authType": "BEARER"}]`
- **THEN** Core answers `422` with one warning, `field: "upstreams[0].authType"`, whose `message` contains
  `requires a key`, and `GET` on the route answers `404`; the same `PUT` with a `key` added then answers `200`

#### Scenario: Custom header route without a key
- **WHEN** the upstream declares `authType: {"type": "CUSTOM_HEADER", "headerName": "X-Api-Token"}` and no `key`
- **THEN** Core answers `422` with the same warning field

#### Scenario: Update without the key
- **WHEN** a route with a `BEARER` upstream and a `key` is stored and an admin sends a `PUT` for it that omits the `key`
- **THEN** Core answers `200` and `GET` on the route answers `200`

#### Scenario: Validate
- **WHEN** an admin validates a `Route` with a `BEARER` upstream and no `key`, with `"precheck": false`
- **THEN** Core answers `200` with `valid: 0`, `failed: 1`, that result `FAILED` with an `error` containing
  `requires a key`, and the route is not written

#### Scenario: Apply
- **WHEN** an admin applies with `"precheck": false` a valid `Interceptor` and a `Route` with a `BEARER` upstream and
  no `key`
- **THEN** Core answers `200` with `applied: 1`, `failed: 1`, the route result `FAILED`, the interceptor answers `200`
  on `GET` and the route answers `404`
