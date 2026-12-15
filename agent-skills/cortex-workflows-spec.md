# Cortex Workflows Specification

This document captures the schema, patterns, and best practices for building Cortex workflows, based on hands-on implementation experience.

## Table of Contents

1. [Workflow Structure](#workflow-structure)
2. [Action Types](#action-types)
3. [Template Variables](#template-variables)
4. [HTTP Requests](#http-requests)
5. [Callbacks and Async Operations](#callbacks-and-async-operations)
6. [Integration with GitHub Actions](#integration-with-github-actions)
7. [Best Practices](#best-practices)
8. [Common Gotchas](#common-gotchas)
9. [CLI Commands](#cli-commands)

---

## Workflow Structure

### Basic Workflow Schema

```yaml
name: Human-readable workflow name
tag: unique-workflow-tag
description: Description of what the workflow does
isDraft: true|false
isRunnableViaApi: true|false

filter:
  type: ENTITY
  ownershipScope: ALL
  entityFilter:
    typeFilter:
      types:
        - portfolio
        - service

variables:
  - slug: variable-name
    type: STRING|NUMBER|BOOLEAN

actions:
  - name: Action Name
    slug: action-slug
    isRootAction: true|false
    outgoingActions:
      - next-action-slug
    schema:
      type: ACTION_TYPE
      # ... action-specific schema

runResponseTemplate: |
  {{ actions.final-action.outputs.result.message }}

failedRunResponseTemplate: |
  Workflow failed. Check logs.

runRestrictionPolicies: []
iconTag: null
```

### Key Fields

| Field | Description |
|-------|-------------|
| `tag` | Unique identifier for the workflow. Used by CLI and API. |
| `isDraft` | If true, workflow is not visible to end users. |
| `isRunnableViaApi` | If true, workflow can be triggered via API. |
| `isRootAction` | Exactly one action must have this set to true - it's the entry point. |
| `outgoingActions` | Array of action slugs that can follow this action. |

### Variable Types

- `STRING` - Text values
- `NUMBER` - Numeric values (integers or floats)
- `BOOLEAN` - true/false values

---

## Action Types

### USER_INPUT

Collects input from the user via a form.

```yaml
schema:
  type: USER_INPUT
  inputs:
    - name: Display label
      description: Help text (optional)
      key: output-key
      required: true
      type: SELECT_FIELD|TEXT_FIELD|NUMBER_FIELD|TEXTAREA_FIELD
      options:          # For SELECT_FIELD only
        - option1
        - option2
      optionsLabels:    # Human-readable labels for options
        - Option 1 Display
        - Option 2 Display
      defaultValue: null
      placeholder: null
      allowAdditionalOptions: false
  inputOverrides: []
  jsValidatorScript: ""
```

**Input Types:**
- `SELECT_FIELD` - Dropdown with predefined options
- `TEXT_FIELD` - Single line text input
- `NUMBER_FIELD` - Numeric input
- `TEXTAREA_FIELD` - Multi-line text input

**Accessing outputs:**
```
actions['action-slug'].outputs['key']
```

### CONDITIONAL_BRANCH

Routes workflow based on conditions.

```yaml
schema:
  type: CONDITIONAL_BRANCH
  branches:
    - name: Branch Name
      slug: branch-slug
      expression: "actions['previous-action'].outputs['key'] == 'value'"
      outgoingAction: target-action-slug
      type: CONDITIONAL
  fallbackBranch: null
  joiningAction: action-slug-where-branches-rejoin  # Optional
```

**Expression syntax:** JavaScript-like expressions with access to `actions` and `variables`.

### SET_VARIABLES

Sets workflow variables from various sources.

```yaml
schema:
  type: SET_VARIABLES
  variables:
    - slug: variable-name
      source:
        type: JAVASCRIPT
        script: |
          // Access actions outputs
          const value = actions['action-slug'].outputs['key'];
          // Access context
          const email = context.initiatedBy.email;
          // Access entity data
          const repo = context.entity.descriptor.info['x-cortex-git'].github.repository;
          return value;
```

**Available in JavaScript:**
- `actions['slug'].outputs` - Outputs from previous actions
- `variables['slug']` - Previously set variables
- `context.initiatedBy.email` - User who started the workflow
- `context.workflowRunId` - Unique ID for this workflow run
- `context.entity.descriptor` - Entity data (if workflow is entity-scoped)
- `context.secrets.SECRET_NAME` - Access secrets

### HTTP_REQUEST (Synchronous)

Makes a synchronous HTTP request and continues immediately.

```yaml
schema:
  type: HTTP_REQUEST
  httpMethod: GET|POST|PUT|DELETE|PATCH
  url: "https://api.example.com/endpoint"
  headers:
    Authorization: "Bearer {{ context.secrets.API_TOKEN }}"
    Content-Type: application/json
  payload: |
    {
      "key": "{{ variables.some-var }}"
    }
```

### HTTP_REQUEST_ASYNC

Makes an HTTP request and waits for a callback before continuing.

```yaml
schema:
  type: HTTP_REQUEST_ASYNC
  httpMethod: POST
  url: "https://api.github.com/repos/{{ variables.repo }}/actions/workflows/workflow.yaml/dispatches"
  headers:
    Accept: application/vnd.github.v3+json
    Authorization: "Bearer {{ context.secrets.GITHUB_TOKEN }}"
    Content-Type: application/json
  payload: |
    {
      "ref": "master",
      "inputs": {
        "callback_url": "{{callbackUrl}}",
        "param": "{{ variables.param }}"
      }
    }
  timeoutInSeconds: 3600
```

**Key points:**
- The `{{callbackUrl}}` template variable provides the URL for callbacks
- Workflow pauses until a callback with `status: "SUCCESS"` or `status: "FAILURE"` is received
- `status: "UPDATE"` callbacks show progress but don't complete the step

**Accessing async response:**
```javascript
// The callback response is in result.output, NOT response
actions['async-action'].outputs.result.output.someField
```

### MANUAL_APPROVAL

Pauses workflow for human approval.

```yaml
schema:
  type: MANUAL_APPROVAL
  approvingTeamIds:
    - team-id-here
  approverDescription: |
    ## Approval Request

    **Field:** {{ variables.field-name }}

    Please review and approve.
```

### JAVASCRIPT

Executes JavaScript code.

```yaml
schema:
  type: JAVASCRIPT
  script: |
    const value = variables['some-var'];

    if (value) {
      return {
        status: 'success',
        message: `Completed with ${value}`
      };
    } else {
      throw new Error('Missing required value');
    }
```

**Outputs:** The return value is available at `actions['slug'].outputs.result`

---

## Template Variables

### Syntax

Template variables use double curly braces:

```
{{ variables.variable-name }}
{{ actions.action-slug.outputs.key }}
{{ context.initiatedBy.email }}
{{ context.secrets.SECRET_NAME }}
{{callbackUrl}}
```

### Important: Spacing Rules

**For `callbackUrl` specifically, do NOT include spaces:**
```yaml
# CORRECT
"callback_url": "{{callbackUrl}}"

# INCORRECT - will not work
"callback_url": "{{ callbackUrl }}"
```

Other template variables work with spaces:
```yaml
# These are fine
"value": "{{ variables.my-var }}"
"email": "{{ context.initiatedBy.email }}"
```

### Available Context Variables

| Variable | Description |
|----------|-------------|
| `{{callbackUrl}}` | Callback URL for async operations |
| `{{ context.initiatedBy.email }}` | Email of user who started workflow |
| `{{ context.workflowRunId }}` | Unique workflow run identifier |
| `{{ context.secrets.NAME }}` | Access to secrets |
| `{{ context.entity.descriptor }}` | Entity data (YAML parsed) |
| `{{ variables.slug }}` | Workflow variables |
| `{{ actions.slug.outputs.key }}` | Action outputs |

---

## HTTP Requests

### Request Methods

- `GET` - Retrieve data
- `POST` - Create resources
- `PUT` - Update/replace resources
- `PATCH` - Partial update
- `DELETE` - Remove resources

### Common Headers

```yaml
headers:
  Accept: application/vnd.github.v3+json
  Authorization: "Bearer {{ context.secrets.API_TOKEN }}"
  Content-Type: application/json
```

### Payload Formatting

Payloads are strings (usually JSON). Use YAML block scalar for multi-line:

```yaml
payload: |
  {
    "key": "value",
    "nested": {
      "field": "{{ variables.value }}"
    }
  }
```

---

## Callbacks and Async Operations

### Callback Format

External systems call back to Cortex using POST:

```bash
curl -X POST \
  -H "Authorization: Bearer $CORTEX_API_KEY" \
  -H "Content-Type: application/json" \
  "$CALLBACK_URL" \
  -d '{
    "status": "SUCCESS",
    "message": "Human-readable message",
    "response": {
      "key": "value",
      "anotherKey": 123
    }
  }'
```

### Callback Status Values

| Status | Effect |
|--------|--------|
| `UPDATE` | Shows progress message, workflow stays paused |
| `SUCCESS` | Completes the async step, workflow continues |
| `FAILURE` | Fails the async step, workflow may error |

### Accessing Callback Data

After an async step completes, access the response:

```javascript
// In SET_VARIABLES or JAVASCRIPT actions
const data = actions['async-step'].outputs.result.output;
const value = data.someField;
```

**Structure:**
```
actions['step'].outputs
├── outboundRequest    # Original request details
│   ├── status         # HTTP status code
│   ├── headers        # Response headers
│   └── body           # Response body (often null for 204)
├── updates            # Array of UPDATE callbacks received
│   └── [{status, message, timestamp}, ...]
└── result             # Final SUCCESS/FAILURE callback
    ├── status         # "SUCCESS" or "FAILURE"
    ├── message        # Human-readable message
    ├── output         # The "response" object from callback <-- USE THIS
    └── timestamp
```

---

## Integration with GitHub Actions

### Triggering GitHub Workflows

Use `workflow_dispatch` to trigger GitHub Actions:

```yaml
# Cortex workflow
schema:
  type: HTTP_REQUEST_ASYNC
  httpMethod: POST
  url: "https://api.github.com/repos/{{ variables.github-repo }}/actions/workflows/my-workflow.yaml/dispatches"
  headers:
    Accept: application/vnd.github.v3+json
    Authorization: "Bearer {{ context.secrets.GITHUB_TOKEN }}"
    Content-Type: application/json
  payload: |
    {
      "ref": "master",
      "inputs": {
        "callback_url": "{{callbackUrl}}",
        "param1": "{{ variables.param1 }}"
      }
    }
  timeoutInSeconds: 3600
```

```yaml
# GitHub workflow
name: My Workflow

on:
  workflow_dispatch:
    inputs:
      callback_url:
        description: 'Cortex callback URL'
        required: true
        type: string
      param1:
        description: 'Parameter'
        required: true
        type: string
```

### Sending Callbacks from GitHub Actions

```yaml
- name: Send callback
  run: |
    curl -X POST \
      -H "Authorization: Bearer ${{ secrets.CORTEX_API_KEY }}" \
      -H "Content-Type: application/json" \
      "${{ inputs.callback_url }}" \
      -d '{
        "status": "SUCCESS",
        "message": "Operation completed",
        "response": {
          "result": "value"
        }
      }'
```

### Passing Callback URLs Between Workflows

When one GitHub workflow triggers another (e.g., via PR merge):

1. **First workflow:** Embed callback URL in PR body or comment
   ```yaml
   - name: Post callback URL
     run: |
       curl -X POST \
         -H "Authorization: Bearer ${{ secrets.GITHUB_TOKEN }}" \
         "https://api.github.com/repos/${{ github.repository }}/issues/${{ inputs.pr_number }}/comments" \
         -d '{"body": "<!-- CORTEX_CALLBACK_URL=${{ inputs.callback_url }} -->"}'
   ```

2. **Second workflow:** Extract from PR comments
   ```yaml
   - name: Get PR comments
     run: |
       COMMENTS=$(gh api repos/${{ github.repository }}/issues/${PR_NUMBER}/comments --jq '.[].body')
       CALLBACK_URL=$(echo "$COMMENTS" | grep -oP '<!-- CORTEX_CALLBACK_URL=\K[^\s]+(?= -->)' || echo "")
   ```

### GitHub Actions Bot Limitation

GitHub Actions workflows triggered by the default `GITHUB_TOKEN` will NOT trigger other workflows (like `on: pull_request` or `on: push`).

**Solution:** Use a Personal Access Token (PAT) stored as a secret:

```yaml
- name: Create PR (triggers CI)
  uses: actions/github-script@v7
  with:
    github-token: ${{ secrets.MY_PAT }}  # NOT secrets.GITHUB_TOKEN
    script: |
      await github.rest.pulls.create({...})
```

---

## Best Practices

### 1. Use Descriptive Slugs

```yaml
# Good
slug: trigger-gh-workflow
slug: set-pr-vars
slug: manual-approval

# Bad
slug: step1
slug: action
```

### 2. Add Step Comments

```yaml
# Step 1: Collect user input
- name: Select Change Type
  slug: select-change-type
  ...

# Step 2: Route based on selection
- name: Route by Change Type
  slug: branch-on-change-type
```

### 3. Handle Errors in Async Steps

Always have a failure callback in GitHub workflows:

```yaml
- name: Handle failure
  if: failure()
  run: |
    curl -X POST ... \
      -d '{"status": "FAILURE", "message": "Step failed", "response": {"error": "..."}}'
```

### 4. Use UPDATE Callbacks for Progress

Keep users informed during long operations:

```yaml
- name: Callback - Starting
  run: curl ... -d '{"status": "UPDATE", "message": "Starting process..."}'

- name: Do work
  run: ...

- name: Callback - Progress
  run: curl ... -d '{"status": "UPDATE", "message": "50% complete..."}'

- name: Callback - Done
  run: curl ... -d '{"status": "SUCCESS", "message": "Complete", "response": {...}}'
```

### 5. Convert Types Explicitly

When passing values between systems, be explicit about types:

```javascript
// In SET_VARIABLES
const value = actions['input'].outputs['number-field'];
return String(value);  // Convert NUMBER to STRING if needed
```

---

## Common Gotchas

### 1. Callback URL Spacing

```yaml
# WRONG - won't work
"callback_url": "{{ callbackUrl }}"

# CORRECT
"callback_url": "{{callbackUrl}}"
```

### 2. Async Response Path

```javascript
// WRONG
actions['step'].outputs.response.field

// CORRECT
actions['step'].outputs.result.output.field
```

### 3. Variable Type Mismatches

```
Error: Invalid value for variable X, should be of type STRING but got NUMBER
```

**Fix:** Use JavaScript to convert:
```javascript
return String(value);
```

### 4. Callback Method

```yaml
# WRONG - use POST, not PUT
curl -X PUT ...

# CORRECT
curl -X POST ...
```

### 5. GitHub Actions Not Triggering

If PR/push workflows don't trigger after actions by GitHub Actions bot:
- Use a PAT instead of `GITHUB_TOKEN`
- Store PAT as repository secret
- Use in actions that create PRs or push commits

### 6. Working Directory in GitHub Actions

When using `defaults.run.working-directory`, remember:
- `run` steps use the working directory
- `actions/*` steps run from repo root

```yaml
defaults:
  run:
    working-directory: terraform/demo

steps:
  - run: cat file.txt              # Looks in terraform/demo/file.txt

  - uses: actions/github-script@v7  # Runs from repo root
    with:
      script: |
        fs.readFileSync('terraform/demo/file.txt')  # Need full path
```

---

## CLI Commands

### Deploy/Update Workflow

```bash
cortex -t <tenant> workflows create -f workflow.yaml
```

### List Workflows

```bash
cortex -t <tenant> workflows list
```

### Get Workflow

```bash
cortex -t <tenant> workflows get --tag workflow-tag
```

### Delete Workflow

```bash
cortex -t <tenant> workflows delete --tag workflow-tag
```

---

## Example: Complete Async Flow

```yaml
# Cortex workflow
- name: Trigger External Process
  slug: trigger-process
  schema:
    type: HTTP_REQUEST_ASYNC
    httpMethod: POST
    url: "https://api.github.com/repos/org/repo/actions/workflows/process.yaml/dispatches"
    headers:
      Authorization: "Bearer {{ context.secrets.GITHUB_TOKEN }}"
      Content-Type: application/json
    payload: |
      {
        "ref": "master",
        "inputs": {
          "callback_url": "{{callbackUrl}}",
          "data": "{{ variables.input-data }}"
        }
      }
    timeoutInSeconds: 3600
  outgoingActions:
    - process-results

- name: Process Results
  slug: process-results
  schema:
    type: SET_VARIABLES
    variables:
      - slug: result
        source:
          type: JAVASCRIPT
          script: |
            return actions['trigger-process'].outputs.result.output.result;
```

```yaml
# GitHub workflow (process.yaml)
on:
  workflow_dispatch:
    inputs:
      callback_url:
        required: true
      data:
        required: true

jobs:
  process:
    runs-on: ubuntu-latest
    steps:
      - name: Update - Starting
        run: |
          curl -X POST \
            -H "Authorization: Bearer ${{ secrets.CORTEX_API_KEY }}" \
            -H "Content-Type: application/json" \
            "${{ inputs.callback_url }}" \
            -d '{"status": "UPDATE", "message": "Processing..."}'

      - name: Do work
        id: work
        run: echo "result=done" >> $GITHUB_OUTPUT

      - name: Success callback
        run: |
          curl -X POST \
            -H "Authorization: Bearer ${{ secrets.CORTEX_API_KEY }}" \
            -H "Content-Type: application/json" \
            "${{ inputs.callback_url }}" \
            -d '{"status": "SUCCESS", "message": "Done", "response": {"result": "${{ steps.work.outputs.result }}"}}'

      - name: Failure callback
        if: failure()
        run: |
          curl -X POST \
            -H "Authorization: Bearer ${{ secrets.CORTEX_API_KEY }}" \
            -H "Content-Type: application/json" \
            "${{ inputs.callback_url }}" \
            -d '{"status": "FAILURE", "message": "Failed", "response": {"error": "Process failed"}}'
```
