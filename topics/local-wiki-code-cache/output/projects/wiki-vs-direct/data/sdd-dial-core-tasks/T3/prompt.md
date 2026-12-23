## Why

Core sends `X-DIAL-DEPLOYMENT-ID` to an origin on only some of the requests it forwards to a deployment:

- interfaces in `translator` mode;
- Anthropic Messages (`/anthropic/v1/messages` and `/count_tokens`), with the body's `model` as the value;
- interceptor calls, with the initial deployment as the value.

A pass-through interface (`openaiChatCompletions`, `openaiEmbeddings`, `openaiResponses`), the deployment feature
endpoints and Responses item operations get no such header from Core. When the deployment sets `overrideName`, the
request path and `X-DIAL-OVERRIDE-NAME` both carry the upstream name, so the origin cannot tell which DIAL deployment
the client called. On top of that, pass-through interfaces and feature endpoints copy a client-sent
`X-DIAL-DEPLOYMENT-ID` to the origin unchanged.

## What Changes

- Core sets `X-DIAL-DEPLOYMENT-ID` to the deployment name on every request it forwards to a deployment's origin
  (models and applications):
  - every interface in any mode: chat completions, embeddings, Responses create and Anthropic Messages;
  - the deployment feature endpoints: `tokenize`, `truncate_prompt`, `rate` and `configuration`;
  - Responses item operations: retrieve, cancel and delete, including background-job polling, which goes back through
    Core's own item route.
- The value replaces any value the client sent.
- Anthropic Messages now sends the deployment name instead of the body's `model`. The two name the same deployment:
  Core looks the deployment up by an exact match on `model`. They can differ only in the spelling of a resource url,
  where the deployment name is the canonical encoded url.
- Interceptor calls are unchanged: they still carry the initial deployment.

Out of scope:

- Toolset and MCP calls (`McpProxyController`): a toolset is not a model or an application.
- Routes (`BaseRouteController`): a route is not a deployment.
- What an alias pass sends. It forwards to Core itself, and the target pass sets the header to the target's name, as
  translator mode already did.

## Requirements

# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: Identity headers for applications and translated interfaces`
- TO: `### Requirement: Identity headers for applications and deployments`

## MODIFIED Requirements

### Requirement: Identity headers for applications and deployments
For an application with `applicationTypeSchemaId`, Core SHALL add `X-DIAL-APPLICATION-ID` with the deployment name,
and `X-DIAL-APPLICATION-PROPERTIES` when the schema asks for it. On every request it forwards to a deployment's origin
(any interface in any mode, the deployment feature endpoints and Responses item operations), Core SHALL set
`X-DIAL-DEPLOYMENT-ID` to the deployment name, replacing any value the client sent.

#### Scenario: Schema application id
- **WHEN** an application with an `applicationTypeSchemaId` is called
- **THEN** the origin request carries `X-DIAL-APPLICATION-ID` equal to the application's name

#### Scenario: Pass-through interface with overrideName
- **WHEN** a client sends a chat completion with `X-DIAL-DEPLOYMENT-ID: spoofed` to model `m` that has
  `overrideName: real-m` and `interfaces.openaiChatCompletions.mode: passthrough`
- **THEN** the origin request carries `X-DIAL-DEPLOYMENT-ID: m` and `X-DIAL-OVERRIDE-NAME: real-m`

#### Scenario: Feature endpoint
- **WHEN** a client sends `POST /v1/deployments/m/tokenize` with `X-DIAL-DEPLOYMENT-ID: spoofed`
- **THEN** the origin request carries `X-DIAL-DEPLOYMENT-ID: m`


# Spec Delta

## MODIFIED Requirements

### Requirement: Item request to the origin
Core SHALL send an item operation to the mapping's deployment with the client's method, no body, the client's query
string, and the origin's id in place of the dial id, at `<responses base>/<upstreamResponseId>` (`/cancel` appended for
cancel) unless an override path applies; it SHALL pin the upstream to the mapping's `upstreamKey` and send only
`API-KEY` (a fresh per-request key), `X-DIAL-DEPLOYMENT-ID`, `X-UPSTREAM-KEY`, `X-UPSTREAM-ENDPOINT` and
`X-UPSTREAM-EXTRA-DATA`.

#### Scenario: Legacy endpoint
- **WHEN** the mapping names `upstream-id-123` on a deployment with `responsesEndpoint: http://adapter/responses` and a
  client sends `POST /openai/v1/responses/dial_test-deployment_123/cancel`
- **THEN** the origin receives `POST http://adapter/responses/upstream-id-123/cancel`

#### Scenario: Interfaces base url
- **WHEN** the deployment declares `interfaces.openaiResponses` with base url `http://adapter` and the client sends
  `GET /openai/v1/responses/dial_test-deployment_123`
- **THEN** the origin receives `GET http://adapter/openai/v1/responses/upstream-id-123`
