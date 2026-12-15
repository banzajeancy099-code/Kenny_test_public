# Security policy

## Scope
This is a public experimental repository. Do not commit API keys, access tokens, database URLs, private certificates, private datasets or personal data.

## Credentials
- Use GitHub Actions Secrets for workflows that genuinely require credentials.
- Use local `.env` files only for local development; these files are ignored by Git.
- Never echo, log, upload or include secret values in reports or artifacts.
- Never connect test workflows to production Neon branches or production services.
- Rotate a credential immediately if it is exposed.

## Reporting a suspected exposure
Do not publish the credential or its value in a public issue. Use GitHub's private vulnerability reporting/security contact mechanisms for the repository owner, and revoke or rotate any potentially exposed credential first.

## CI boundary
The KTE unit-test and curated archive-validation workflows must remain credential-free. They must not collect external API data, write to Neon, train models or deploy services.
