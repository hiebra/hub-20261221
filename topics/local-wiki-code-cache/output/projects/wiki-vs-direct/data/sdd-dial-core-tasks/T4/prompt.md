## Why

When a toolset or an application in the `platform` bucket is recorded as an invalid entity, `GET /v1/toolsets/platform/{name}`
and `GET /v1/applications/platform/{name}` answer with the stored blob. `auth_settings.client_secret` and
`code_verifier` of a toolset, and the same two fields in each `external_services.<name>.auth_settings` of an application,
come back as the ciphertext stored in the blob, without the redaction a valid entity gets. The invalid branch only drops
fields marked `@EncryptedField`, and these secrets are not marked: they are encrypted by a separate service and held
decrypted in the merged config.

An entity becomes invalid when its secret does not decrypt. A system import of an archive without `encryption-keys/`
does that: the key already in the target environment cannot decrypt the imported secrets.

## What Changes

- The single-entity GET of an invalid toolset or application leaves out `client_secret`, `code_verifier` and
  `client_secret_hint` from the toolset's `auth_settings` and from every `external_services.*.auth_settings` of the
  application.
- The response never carries a `client_secret_hint` for an invalid entity, also for an admin. A hint is the last
  characters of the plaintext secret; for a value that failed to decrypt it would be computed from ciphertext.
- Every other field of the invalid payload, `name`, `status` and `validationWarnings` stay as they are.

Out of scope:

- The valid-entity GET, which already redacts.
- Other readers of a raw secret: `ConfigFileMigrateController` has its own redaction and is not touched.
- Why the secret did not decrypt, and writing a new secret over an undecryptable one (a toolset `PUT` decrypts the
  stored secret first).
- Listings: they answer from blob metadata, not from the invalid record's payload.
- A blob written by hand with camelCase keys (`authSettings`, `clientSecret`). The deserializer accepts them as aliases,
  but every Core write path stores snake_case, so the redaction matches snake_case only.

## Requirements

# Spec Delta

## ADDED Requirements

### Requirement: Invalid entity read omits auth-settings secrets
A per-entity GET of a recorded invalid toolset or application SHALL NOT return `client_secret`, `code_verifier` or
`client_secret_hint` from the toolset's `auth_settings` or from the `auth_settings` of each of the application's
`external_services`, and SHALL NOT add a `client_secret_hint` of its own, because the stored value may not decrypt.
This comes on top of the fields "Invalid entity on read" already omits.

#### Scenario: Toolset secret that does not decrypt
- **WHEN** the blob `toolsets/platform/bad-secret-toolset` holds `auth_settings` with `authentication_type: OAUTH`,
  `client_id`, and a `client_secret` and `code_verifier` that the running key cannot decrypt, the config reloads, and
  an admin sends `GET /v1/toolsets/platform/bad-secret-toolset`
- **THEN** Core answers `200` with `status: "invalid"`, `auth_settings.client_id` still present, and no
  `client_secret`, `code_verifier` or `client_secret_hint`; the body contains neither stored ciphertext

#### Scenario: Application external service secret that does not decrypt
- **WHEN** the blob `applications/platform/bad-secret-app` holds `external_services.github.auth_settings` with a
  `client_secret` that the running key cannot decrypt, the config reloads, and an admin sends
  `GET /v1/applications/platform/bad-secret-app`
- **THEN** Core answers `200` with `status: "invalid"`, `external_services.github.display_name` still present, and no
  `client_secret`, `code_verifier` or `client_secret_hint` under `external_services.github.auth_settings`; the body
  does not contain the stored ciphertext
