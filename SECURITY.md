# Security Policy

## Supported versions

Prompt Picker is currently an early-stage project.

| Version | Supported |
|---|---|
| 0.1.x | Yes |
| Earlier versions | No |

## Report a vulnerability

Do not open a public issue containing vulnerability details, API keys, private
prompts, personal information, or other sensitive data.

Use the repository's **Security** tab and select **Report a vulnerability** to
create a private report:

<https://github.com/super-newbie94/prompt-picker/security/advisories/new>

If private vulnerability reporting is unavailable, contact the maintainer
through the private contact options on
[@super-newbie94](https://github.com/super-newbie94) and request a private
channel. Do not include sensitive details in the initial public message.

Please include:

- The affected version or commit.
- A clear description of the issue and its impact.
- Minimal reproduction steps or a proof of concept.
- Any suggested mitigation.

Reports are acknowledged and handled on a best-effort basis. A response time or
resolution date is not guaranteed.

## Credential exposure

Prompt Picker reads `DEEPSEEK_API_KEY` from the environment and must never print
its value. If a real key is exposed in a chat, issue, log, screenshot, commit, or
shell history:

1. Revoke it immediately in the provider console.
2. Generate a replacement key.
3. Enter the replacement only in a trusted local environment.
4. Do not attempt to conceal exposure by deleting only the visible message or
   latest Git commit.

## Data boundary

Searching and copying stored prompts is offline. After explicit confirmation,
`prompt add` sends the complete prompt body to DeepSeek for metadata extraction.
Users are responsible for deciding whether that content is appropriate to send
to the configured service.
