# AWS setup for the Paala build (done 12 Dec 2026)

Read this before any `aws` or `sam` command in the build session.

## Installed (user space, no sudo)

| Tool | Version | Path |
|---|---|---|
| AWS CLI v2 | 2.43.7 | `~/.local/bin/aws` (install dir `~/.local/aws-cli`) |
| AWS SAM CLI | 1.175.0 | `~/.local/bin/sam` (installed with `uv tool install aws-sam-cli`) |

`~/.local/bin` is already on PATH. Update later with the AWS zip installer (`./aws/install --update -i ~/.local/aws-cli -b ~/.local/bin`) and `uv tool upgrade aws-sam-cli`.

## Credentials: `aws login`, no access keys

- `~/.aws/config` has `[profile paala]` and `[default]`, both `region = ap-south-1`, `output = json`.
- Sign-in is `aws login --profile paala`. It opens the console sign-in in the browser and stores **temporary** credentials plus a refresh token. The CLI refreshes them on its own while the refresh token is valid.
- **Deepesh runs `aws login` himself** in a terminal. Agents never create access keys or IAM users, and never paste or print credentials.
- Check the session before working: `aws sts get-caller-identity --profile paala`. If it fails with an expired-token error, ask Deepesh to run `aws login --profile paala` again.
- Use `export AWS_PROFILE=paala` in the build shell, or pass `--profile paala` to every `aws` and `sam` command, including `sam deploy`.

## Account and money

- Region: **ap-south-1 (Mumbai)**, as in PAALA_PLAN.md §2. Bedrock (optional `/why`) needs a region where the chosen model is available. Check that before using it.
- Credits as of 12 Dec 2026: **$138.89** available, expiring 3 Jul 2027 ($98.89 Free Tier credit, plus $20 EC2 and $20 Lambda "Explore AWS" credits).
- **Budgets** (created 12 Dec, template "Monthly cost budget", **excluding credits and refunds**, so they track real usage):
  - `paala-monthly-10usd`: $10 per month
  - `paala-monthly-50usd`: $50 per month
  - Both alert 18deepnar@gmail.com at 85% actual, 100% actual and 100% forecast. **The email recipient must be confirmed** from AWS's verification mail before alerts arrive (rule for recipients added after 30 Sep 2026).
- Tag every SAM stack with `project=paala`. Delete demo stacks after judging (`sam delete --stack-name ... --profile paala`).

## Status (12 Dec)

- `aws login --profile paala` done by Deepesh 12 Dec (temporary credentials; rerun when expired).

- Confirming the budget alert email.
- Bedrock model access, only if `/why` is built.
- Winter Hacks student verification: **verified 12 Dec**.
