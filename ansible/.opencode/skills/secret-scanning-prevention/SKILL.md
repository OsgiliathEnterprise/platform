---
name: secret-scanning-prevention
description: "Prevent accidental secret exposure in repositories — automated scanning, pre-commit hooks, credential rotation, and incident response based on real-world incidents like the CISA GitHub leak."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, secrets, scanning, git, pre-commit, credential-management, incident-response]
    related_skills: [ai-multi-turn-security-testing, gitlab-devsecops-pipeline]
---

# Secret Scanning & Prevention

Even elite cybersecurity agencies (like CISA) accidentally expose sensitive data in public repositories. This skill provides a comprehensive framework for preventing, detecting, and responding to secret exposure incidents.

## Trigger Conditions

- Setting up a new development repository
- After discovering exposed credentials in any repository
- Implementing security policies for development teams
- Preparing for compliance audits (SOC2, ISO 27001, etc.)
- After a security incident involving credential exposure
- Onboarding new developers to secure workflows

## Prerequisites

- Git repository access
- Administrative access to CI/CD pipelines
- Access to secret management tools (vaults, secret managers)
- Developer team coordination for policy enforcement

## Step-by-Step Instructions

### 1. Deploy Pre-Commit Secret Scanning

```bash
# Install detect-secrets (Yelp)
pip install detect-secrets

# Initialize baseline for your repository
detect-secrets scan > .secrets.baseline

# Add pre-commit hook
detect-secrets hook --baseline .secrets.baseline

# Install gitleaks (Zricethezav)
brew install gitleaks  # macOS
# or download from https://github.com/gitleaks/gitleaks/releases

# Run gitleaks scan
gitleaks detect --source . -v

# Install git-secrets (AWS)
git clone https://github.com/awslabs/git-secrets.git
cd git-secrets && make install
cd ..

# Enable git-secrets for your repository
git secrets --install
git secrets --add '<password>'
git secrets --add 'AKIA[0-9A-Z]{16}'  # AWS access keys
```

### 2. Configure Pre-Commit Hooks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/Yelp/detect-secrets
    rev: v1.5.0
    hooks:
      - id: detect-secrets
        args: ['--baseline', '.secrets.baseline']
        stages: [commit]

  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.18.1
    hooks:
      - id: gitleaks
        stages: [commit]

  - repo: https://github.com/bridgecrewio/checkov
    rev: 3.0.0
    hooks:
      - id: checkov
        args: ['--skip-check', 'CKV_DOCKER_2']
        stages: [commit]
```

### 3. Set Up CI/CD Secret Scanning

```yaml
# GitHub Actions example
name: Secret Scanning
on: [push, pull_request]

jobs:
  scan-secrets:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0  # Full history for gitleaks

      - name: Run Gitleaks
        uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}

      - name: Run detect-secrets
        run: |
          pip install detect-secrets
          detect-secrets scan --baseline .secrets.baseline
```

### 4. Configure Repository Access Controls

```bash
# GitHub: Enable private-by-default for organization
# Settings → Organizations → [Your Org] → Repositories
# Check "Private by default"

# GitLab: Set default project visibility
# Admin → Settings → General → Default project visibility → Private

# Audit current public repositories
gh api orgs/YOUR_ORG/repos --jq '.[] | select(.private == false) | .full_name'

# GitLab equivalent
curl --header "PRIVATE-TOKEN: $GITLAB_TOKEN" \
  "https://gitlab.com/api/v4/projects?visibility=public"
```

### 5. Implement Credential Rotation

```bash
# AWS: Rotate access keys
aws iam list-access-keys --user $USER
aws iam delete-access-key --user $USER --access-key-id $OLD_KEY
aws iam create-access-key --user $USER

# SSH Keys: Rotate regularly
ssh-keygen -t ed25519 -C "your-email@example.com" -f ~/.ssh/id_ed25519_new
# Add new public key to GitHub/GitLab, remove old key

# Database credentials: Use short-lived tokens
# PostgreSQL with rds_iam or similar
# MongoDB with automatic key rotation
```

### 6. Set Up External Monitoring

```bash
# GitGuardian (commercial) — monitors public repos for your secrets
# Configure webhook for instant notification

# TruffleHog (open source) — scan git history
pip install trufflehog
trufflehog git file://./your-repo --json

# GitHub Secret Scanning (built-in)
# Enable in repository Settings → Code security → Secret scanning
```

### 7. Respond to Secret Exposure Incident

```bash
# Step 1: IMMEDIATELY rotate all exposed credentials
# - Do NOT just remove the secret from the repo
# - Assume the secret is compromised

# Step 2: Remove secret from git history (not just latest commit)
# Install git-filter-repo
pip install git-filter-repo

# Remove the file containing the secret from all history
git-filter-repo --path <secret-file> --invert-paths

# Step 3: Force push (coordinate with team)
git push --force --all

# Step 4: Notify team and revoke all affected access tokens
# Step 5: Audit for additional exposure
trufflehog git file://./your-repo --json > exposure_audit.json
```

## Incident Response Checklist

When a secret exposure is discovered:

- [ ] **IMMEDIATELY rotate all exposed credentials** — assume compromise
- [ ] Identify scope: which secrets, which systems, how long exposed
- [ ] Remove secrets from git history (not just latest commit)
- [ ] Force push cleaned history
- [ ] Audit all systems accessed with compromised credentials
- [ ] Check for unauthorized access using exposed credentials
- [ ] File incident report
- [ ] Update secret scanning rules to catch this type of secret
- [ ] Conduct post-incident review with development team
- [ ] Update security training materials

## Real-World Case Study: CISA GitHub Leak

| Detail | Value |
|--------|-------|
| Agency | CISA (US DHS) |
| Exposure Duration | November 2025 – May 2026 (6 months) |
| Data Volume | 844 MB |
| Repository Name | `Private-CISA` (public despite naming) |
| Contents | SSH keys, passwords, AWS tokens, SAML certs, K8s manifests |
| Detection | GitGuardian public monitoring |
| Key Lesson | Naming ≠ Access Controls |

## Best Practices

- **Private-by-default** — all repositories should be private unless explicitly approved for public access
- **Pre-commit hooks are mandatory** — block commits containing secrets at the source
- **CI/CD scanning is backup** — catches what pre-commit hooks miss (history, rebases)
- **External monitoring** — someone else's scanner may find what yours missed
- **Rotate credentials regularly** — automated rotation where possible
- **Use secret managers** — HashiCorp Vault, AWS Secrets Manager, GCP Secret Manager
- **Never commit secrets** — use environment variables, `.env` files (in `.gitignore`), or secret managers
- **Audit IAM regularly** — review active credentials and access paths
- **Train developers** — security training focused on practical secret handling
- **Assume any committed secret is compromised** — rotate immediately, no exceptions

## Troubleshooting

### Pre-Commit Hook Blocks Legitimate Commits

- **Cause:** False positive — the scanner detected a pattern that looks like a secret
- **Fix:** Add to allowlist: `detect-secrets parse <allowed-value> --include-verbose`
- **Alternative:** Use `.secrets.baseline` to pre-approve known false positives

### Gitleaks Misses Custom Secret Patterns

- **Cause:** Default rules don't cover your organization's secret formats
- **Fix:** Add custom rules in `gitleaks.toml`:
  ```toml
  [rules]
  [rules.custom-api-key]
  description = "Custom API Key"
  regex = '''custom_[A-Za-z0-9]{32}'''
  ```

### Git History Cleanup Fails

- **Cause:** Remote repository has been cloned by team members
- **Fix:** After force-push, require all team members to re-clone (not `git pull`)
- **Alternative:** Use GitHub's "Remove sensitive data" guide for coordinated cleanup

### External Monitoring Alerts on False Positives

- **Cause:** Monitoring tool detected a pattern in public code that matches your secrets
- **Fix:** Verify if the alert is genuine before rotating credentials
- **Prevention:** Use unique prefixes for your secrets to reduce false positive matching

## Common Pitfalls

- **Removing secret from latest commit only** — the secret remains in git history; use `git-filter-repo` or BFG Repo-Cleaner
- **Not rotating credentials** — removing from repo does not invalidate the secret
- **Trusting repository naming** — "Private-CISA" was still public; verify actual visibility settings
- **Skipping CI/CD scanning** — pre-commit hooks can be bypassed with `--no-verify`
- **No external monitoring** — your internal scanners may miss what external tools catch
- **Delayed credential rotation** — some CISA tokens were still valid 6 months after exposure
- **Ignoring git LFS** — secrets in large files tracked by LFS also need scanning

## References

- [GitGuardian Blog: CISA Credential Exposure](https://blog.gitguardian.com/cisa-credentials-exposed/)
- [GitHub: Removing Sensitive Data Documentation](https://docs.github.com/en/code-security/secret-scanning/removing-a-secret-from-history)
- [detect-secrets Documentation](https://github.com/Yelp/detect-secrets)
- [Gitleaks Documentation](https://github.com/gitleaks/gitleaks)
- [TruffleHog Documentation](https://github.com/trufflesecurity/trufflehog)
- [OWASP: Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
