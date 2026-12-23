## Why

Operators have no structured place to say who hosts a model, when it is deprecated, or when the provider stops serving
it. They put it in `description` or `descriptionKeywords`, which clients cannot read as data. Providers retire models
regularly, so enterprises need this in the model schema.

## What Changes

- A model takes three optional, informational fields: `provider` (free-form text, such as `AWS`, `Google`, `Azure`),
  `deprecationDate` and `endOfService` (dates written `YYYY-MM-DD`).
- The config file and the Configuration API (`/v1/models/platform/{path}`) use `provider`, `deprecationDate` and
  `endOfService`; `deprecation_date` and `end_of_service` are accepted as aliases.
- `GET /openai/models` returns `provider`, `deprecation_date` and `end_of_service` next to `display_version`, and leaves
  out a field that is not set.
- A model entry of an alias shows the target model's three values.

Out of scope:

- Applications, routers and toolsets: the fields are on models only.
- Any behaviour that reads the fields: Core does not validate the dates, compare them, warn, or refuse calls after
  them.
- `lifecycle_status` of the model listing, which stays as it is.
- The Terraform provider, which follows as its own change.

## Requirements

# Spec Delta

## MODIFIED Requirements

### Requirement: Content of an alias entry
A listing entry of an alias SHALL carry the alias's name and display fields and the target's features, pricing,
limits, defaults, interfaces, provider and lifecycle dates (`provider`, `deprecation_date`, `end_of_service`), and
SHALL NOT carry the target's path or endpoint. The display name, description,
icon, intro and keywords SHALL be the target's when the alias does not set them; the display version, author, dates
and catalog fields SHALL NOT fall back to the target's.

#### Scenario: Model entry
- **WHEN** a caller with `default-user` lists `/openai/models`
- **THEN** the list has `assistant` with `display_name` `Assistant` and the pricing of `gpt-4-internal`, and not `gpt-4-internal`

#### Scenario: Display fields of the target
- **WHEN** an alias sets none of `displayName`, `description`, `iconUrl` and `displayVersion`, and its target model has all of them
- **THEN** `/openai/models` shows the alias with the model's display name, description and icon, and without a display version

#### Scenario: Application shown as a model
- **WHEN** an alias with `presentAs: model` targets an application
- **THEN** `/openai/models/<alias>` answers `200` with `object` `model`

#### Scenario: Provider and lifecycle dates of the target
- **WHEN** an alias targets a model with `provider` `Azure`, `deprecationDate` `2027-06-30` and `endOfService`
  `2027-12-31`
- **THEN** `/openai/models` shows the alias with the same `provider`, `deprecation_date` and `end_of_service`


# Spec Delta

## ADDED Requirements

### Requirement: Model provider and lifecycle dates
A model in the config file or the Configuration API MAY declare `provider` (free text), `deprecationDate` and
`endOfService` (dates written `YYYY-MM-DD`); `deprecation_date` and `end_of_service` SHALL be accepted as aliases.
Core SHALL store and return the values as written and SHALL NOT validate, compare or act on them. Applications,
routers and toolsets SHALL NOT take them.

#### Scenario: Written through the Configuration API
- **WHEN** an admin sends `PUT /v1/models/platform/m` with `provider` `AWS`, `deprecationDate` `2027-01-15` and
  `endOfService` `2027-07-01`, then `GET /v1/models/platform/m`
- **THEN** the answer has the same three values under those names

### Requirement: Model listing shows provider and lifecycle dates
`GET /openai/models` SHALL return a model's values as `provider`, `deprecation_date` and `end_of_service`, and SHALL
leave out a field that is not set.

#### Scenario: Listing of a model with the fields
- **WHEN** a config model `test-model-v1` sets `provider` `Azure`, `deprecationDate` `2027-06-30` and `endOfService`
  `2027-12-31`, and a caller sends `GET /openai/models`
- **THEN** the entry `test-model-v1` has `provider` `Azure`, `deprecation_date` `2027-06-30` and `end_of_service`
  `2027-12-31`

#### Scenario: Listing of a model without the fields
- **WHEN** a model sets none of the three and a caller sends `GET /openai/models`
- **THEN** the entry has none of `provider`, `deprecation_date` and `end_of_service`
