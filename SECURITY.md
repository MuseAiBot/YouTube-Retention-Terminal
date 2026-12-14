# Security Policy

Report vulnerabilities through GitHub private vulnerability reporting on this repo.

This program never asks for or stores a Google password. The refresh token
lives outside the repo at ~/.config/youtube-retention-terminal/token.json
with mode 600. Never commit client_secrets.json or token.json.
