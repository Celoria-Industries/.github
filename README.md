# Celoria Industries — Central `.github` Repository

This repository serves as the organization-wide configuration and workflow hub for **Celoria Industries**. It centralizes continuous integration and delivery (CI/CD) pipelines into reusable GitHub Actions workflows, provides 1-click starter workflow templates for newly provisioned workload repositories, and enforces organizational quality and native security standards.

---

## 📑 Table of Contents

- [Overview & Architecture](#overview--architecture)
- [Why Node.js / TypeScript Ubiquity?](#why-nodejs--typescript-ubiquity)
- [Native GitHub Advanced Security (GHAS)](#native-github-advanced-security-ghas)
- [Quickstart: 1-Click Starter Workflow](#quickstart-1-click-starter-workflow)
- [Manual Setup: Caller Workflow Example](#manual-setup-caller-workflow-example)
- [Workflow Specification: `standard-ci.yml`](#workflow-specification-standard-ciyml)
  - [Inputs Reference](#inputs-reference)
  - [Secrets Reference](#secrets-reference)
- [Required GitHub Repository Settings](#required-github-repository-settings)
- [Workload Examples](#workload-examples)
  - [1. Fastify Backend Microservice](#1-fastify-backend-microservice)
  - [2. Next.js Web Application](#2-nextjs-web-application)
  - [3. Monorepo / Subdirectory Workload](#3-monorepo--subdirectory-workload)
- [Security & Governance](#security--governance)

---

## Overview & Architecture

Instead of duplicating hundred-line workflow files across every workload repository, Celoria Industries maintains a **single source of truth** in this repository.

```
Workload Repository (e.g. auth-service or web-portal)
└── .github/workflows/ci.yml
         │
         │ (workflow_call + secrets: inherit)
         ▼
Celoria-Industries/.github
└── .github/workflows/standard-ci.yml
         ├── Node CI (Setup, Cache, Linting, Typecheck, Unit Tests, Build)
         ├── GHAS CodeQL SAST Analysis (Deep semantic code security scan)
         └── GHAS Dependency Review & Audit (PR supply-chain vulnerability gate)
```

---

## Why Node.js / TypeScript Ubiquity?

Celoria Industries standardizes on **Node.js + TypeScript** across both backend and frontend systems:
- **Fastify for Backend APIs**: Delivers extreme throughput and low overhead, outperforming traditional synchronous and asynchronous alternatives while providing full schema-based validation (TypeBox / JSON Schema).
- **Next.js for Frontend Web**: Server-side rendering, React Server Components, and seamless modern UX.
- **Language Ubiquity**: DTOs, schemas, utility libraries, and types are shared seamlessly across client and server with zero impedance mismatch.

---

## Native GitHub Advanced Security (GHAS)

We rely strictly on native GitHub features rather than external SaaS security scanners:
1. **GitHub CodeQL SAST**: Performs deep semantic analysis (`javascript-typescript`) using official security queries (`security-extended`, `security-and-quality`). Results publish directly into the repository's **Security → Code scanning alerts** tab.
2. **GitHub Secret Scanning & Push Protection**: Natively prevents credentials and private keys from entering the git commit history.
3. **GitHub Dependency Review**: Evaluates pull requests against the GitHub Advisory Database to block vulnerable dependencies before merge.
4. **Native npm Audit**: Inspects dependencies for known security advisories.

---

## Quickstart: 1-Click Starter Workflow

When bootstrapping a new workload repository inside the `Celoria-Industries` organization:

1. Navigate to the **Actions** tab in your repository.
2. Click **New workflow**.
3. Under the **Workflows created by Celoria Industries** section, select **Celoria Standard CI/CD**.
4. Click **Configure**.
5. Commit the template to your repository's default branch (`main`).

Your repository is now protected by organization-standard CI and GHAS security.

---

## Manual Setup: Caller Workflow Example

To manually add or update the CI pipeline in any existing repository, create `.github/workflows/ci.yml` in your workload repository:

```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

permissions:
  actions: read
  contents: read
  pull-requests: write
  security-events: write

jobs:
  ci:
    name: Celoria Standard CI
    uses: Celoria-Industries/.github/.github/workflows/standard-ci.yml@main
    with:
      node-version: '26'
      working-directory: '.'
      validation-script: 'scripts/ci-validation.sh'
      run-lint: true
      run-typecheck: true
      run-tests: true
      run-build: true
      enable-codeql: false
      enable-dependency-review: false
    secrets: inherit
```

---

## Workflow Specification: `standard-ci.yml`

**Location:** `.github/workflows/standard-ci.yml`  
**Trigger:** `workflow_call`

### Inputs Reference

| Input | Type | Default | Required | Description |
|---|---|---|---|---|
| `node-version` | `string` | `'26'` | No | Node.js version to install and configure via `actions/setup-node@v7`. |
| `working-directory`| `string` | `'.'` | No | Path relative to repository root containing the application codebase. |
| `validation-script` | `string` | — | Yes | Required repository-owned validation script, relative to `working-directory`. The reusable workflow runs it in the stable `Required Validation` job, which can be enforced as a branch-protection check. |
| `run-lint` | `boolean` | `true` | No | Whether to execute linter scripts (`npm run lint --if-present`). |
| `run-typecheck` | `boolean` | `true` | No | Whether to execute TypeScript type checking (`tsc --noEmit`). |
| `run-tests` | `boolean` | `true` | No | Whether to execute automated tests (`npm test --if-present`). |
| `run-build` | `boolean` | `true` | No | Whether to verify application build (`npm run build --if-present`). |
| `enable-codeql` | `boolean` | `false` | No | Whether to run GitHub Advanced Security CodeQL SAST analysis. Enable after CodeQL/code scanning is available for the repository. |
| `enable-dependency-review` | `boolean` | `false` | No | Whether to run GHAS Dependency Review on pull requests. Enable after the dependency graph is available for the repository. Native `npm audit` runs independently in Node.js CI and fails on high or critical findings. |

### Secrets Reference

Workload repositories should invoke the workflow with `secrets: inherit`.

| Secret | Required | Description |
|---|---|---|
| `CODECOV_TOKEN` | Optional | API token for reporting test coverage results to Codecov (if applicable). |

---

## Container Images & Standards

- `container-image.yml` builds a `Containerfile` with Podman and publishes SHA-tagged images to ECR. A starter template is provided. Publishing requires `image-name`, `cache-repository`, `aws-region`, and `ecr-push-role-arn`; the caller grants `id-token: write` and the role trusts only the caller's `main` branch. The image repository should use immutable tags; the separate, mutable cache repository must be provisioned in the same account and region, with the role authorized to pull and push both repositories. Cache images include intermediate build stages: keep secrets out of the build context and container layers. Main-branch publishing uses `--cache-from` and `--cache-to`; pull requests build without AWS credentials or remote caching. The optional `commit` input publishes a full SHA that is an ancestor of the triggering main commit, for initial rollout or recovery. Re-publishing an existing SHA to an immutable repository fails.
- The optional string `node-image` input defaults to empty. When nonempty and `push: true`, it passes `--build-arg NODE_IMAGE=<value>` after ECR login, allowing callers to select an ECR-cached Node base image. The Containerfile must declare a global `ARG NODE_IMAGE=node:26-slim` (or its existing public Node default) before the first `FROM` and use `FROM ${NODE_IMAGE}` for each Node stage. Empty inputs preserve the Containerfile default; `push: false` ignores the override, so PR builds and local builds keep using the public default. Provision the cache and authorize the CI role to pull the selected image before opting in; an operator pull does not verify CI-role access.
- `playwright.yml` runs `npm run test:e2e` with Chromium and uploads Playwright reports. Call it with `node-version` and optional `working-directory`; callers need only `contents: read`.
- `dependabot-auto-merge.yml` enables squash auto-merge for Dependabot
  minor and patch updates. This repository runs it on `pull_request_target`
  so Dependabot events use trusted base-branch code and can receive the
  required write permissions. Reusable callers must also use
  `pull_request_target` with a
  Dependabot-author guard and grant `contents: write` and
  `pull-requests: write`. The reusable job never checks out or executes
  pull-request code; callers must not add steps that execute pull-request
  code with these permissions. Callers may opt into major security updates with
  `auto-merge-security-major: true` and `secrets: inherit`. Configure the
  `DEPENDABOT_ALERTS_APP_ID` Actions variable and the
  `DEPENDABOT_ALERTS_APP_PRIVATE_KEY` Actions secret in each caller, or make
  organization-level values available to it. Install that GitHub App on the
  caller repository with read-only Contents, Pull requests and Dependabot
  alerts permissions. The workflow enables auto-merge only when an open alert
  links to that exact Dependabot PR. Missing credentials or lookup failures
  fail the job rather than merging; ordinary major updates remain unmerged.
  Merge the shared workflow change before enabling the input in callers.
  Without the input, no additional secrets are required.
  Enable repository auto-merge, allow squash merging, and require the appropriate
  CI checks on the target branch first; otherwise a pull request could merge
  without waiting for CI. Existing pull requests must be reopened or updated
  to trigger the caller. A separate failing audit or other required check can
  still block a security PR and requires attention.
- The ECR workflow replaces the old GHCR-based interface: migrate existing callers to the new inputs and provision cache repositories and OIDC permissions before switching them to `@main`. Older callers pinned to a different ref are unaffected until updated.
- Legacy staging promotion remains disabled. A separate foundation-only saved-plan apply workflow requires explicit human main dispatch, current signed evidence, one-time ledger consumption and protected-environment opt-ins; trust/provisioning and activation remain manual. See the [staging promotion runbook](standards/staging-promotion.md) for prerequisites and remaining blockers.
- Container conventions, including the `/-/livez`, `/-/readyz`, `/-/healthz` and `/-/metricsz` probe standard, live in [`standards/containers.md`](standards/containers.md).
- Service-to-service authentication (IAM/SigV4 via Pod Identity, no shared long-lived keys) is specified in [`standards/service-auth.md`](standards/service-auth.md).

## Required GitHub Repository Settings

### 1. Enable Reusable Workflow Access (if repository is private)
If this `.github` repository is configured as **Private** or **Internal**, GitHub blocks other repositories in the organization from calling its reusable workflows by default.

1. In this repository (`Celoria-Industries/.github`), navigate to **Settings**.
2. In the left navigation, select **Actions** → **General**.
3. Scroll down to **Access**.
4. Select **Accessible from repositories in the 'Celoria-Industries' organization**.
5. Click **Save**.

### 2. Enable GitHub Advanced Security (GHAS) in Workload Repos
CodeQL and Dependency Review are disabled by default so CI continues to work before the organization enables the required security features. The caller must still grant the permissions requested by the reusable workflow, even when these optional jobs are disabled. After the features are enabled, set the corresponding reusable-workflow inputs to `true`.

1. In the target workload repository, navigate to **Settings** → **Code security and analysis**.
2. Ensure the following are enabled:
   - **GitHub Advanced Security**
   - **Dependency graph**
   - **Dependabot alerts & Dependabot security updates**
   - **Secret scanning** and **Push protection**
   - **Code scanning** (CodeQL will populate results via SARIF from this workflow)

### 3. Require the Shared Validation Check
To enforce repository-specific integration or frontend validation, add **`Celoria Standard CI / Required Validation`** as a required status check in the workload repository's branch protection or ruleset. The reusable workflow always runs the caller-provided `validation-script`; a missing script or failed command fails this check.

---

## Workload Examples

### 1. Fastify Backend Microservice

```yaml
name: Backend CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

permissions:
  actions: read
  contents: read
  pull-requests: write
  security-events: write

jobs:
  backend-ci:
    uses: Celoria-Industries/.github/.github/workflows/standard-ci.yml@main
    with:
      node-version: '26'
      validation-script: 'scripts/ci-validation.sh'
      run-typecheck: true
      run-tests: true
      run-build: true
      enable-codeql: false
    secrets: inherit
```

### 2. Next.js Web Application

```yaml
name: Frontend CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

permissions:
  actions: read
  contents: read
  pull-requests: write
  security-events: write

jobs:
  frontend-ci:
    uses: Celoria-Industries/.github/.github/workflows/standard-ci.yml@main
    with:
      node-version: '26'
      validation-script: 'scripts/ci-validation.sh'
      run-lint: true
      run-build: true
      enable-codeql: false
    secrets: inherit
```

### 3. Monorepo / Subdirectory Workload

If your Fastify service or Next.js app is located in a subfolder (e.g., `services/api` or `apps/web`):

```yaml
name: Subdirectory Workload CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

permissions:
  actions: read
  contents: read
  pull-requests: write
  security-events: write

jobs:
  service-ci:
    uses: Celoria-Industries/.github/.github/workflows/standard-ci.yml@main
    with:
      working-directory: 'services/api'
      node-version: '26'
      validation-script: 'scripts/ci-validation.sh'
    secrets: inherit
```

---

## Security & Governance

- **Permissions**: Root permissions in `standard-ci.yml` default to `contents: read`. The reusable workflow requests elevated permissions per job only when those jobs are enabled.
- **Opt-in security permissions**: When enabling CodeQL, grant `actions: read` and `security-events: write` in the caller workflow. When enabling Dependency Review, also grant `pull-requests: write` for PR comments. The reusable workflow cannot elevate permissions beyond those granted by the caller.
- **Secrets Isolation**: No hardcoded credentials exist in workflows. All sensitive keys are passed dynamically through GitHub Secrets inheritance.
- **Workflow Versioning**: Workload repositories can pin to `@main` for automatic continuous updates, or pin to a tagged release (e.g. `@v1`, `@v1.2.0`) or commit SHA for immutable pipelines.