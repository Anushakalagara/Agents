# Authentication Incident Runbook

## Common Symptoms
- Users cannot sign in through SSO.
- Login attempts fail after token validation.
- New sessions fail while existing sessions remain active.

## Checks
1. Review identity provider status and certificate validity.
2. Confirm token expiry handling and clock skew settings.
3. Inspect the latest auth configuration or secret rotation.
4. Validate callback URLs, certificates, and environment-specific auth settings.

## Communication Guidance
- If sign-in failures affect multiple customers or regions, classify at least high severity.
- Share workaround instructions if existing sessions remain usable.
